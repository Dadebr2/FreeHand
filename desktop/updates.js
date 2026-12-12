// Release discovery is separate from installation: preview releases need not have a prerelease SemVer suffix.
const { createHash } = require("node:crypto");
const { createReadStream } = require("node:fs");
const semver = require("semver");
const RELEASES = "https://github.com/Dadebr2/FreeHand/releases";
const API = "https://api.github.com/repos/Dadebr2/FreeHand/releases";

async function publishedReleases(channel, request = fetch, scan = false) {
  if (!["preview", "stable"].includes(channel)) throw new Error("Invalid update channel");
  const stableLatest = channel === "stable" && !scan;
  const response = await request(stableLatest ? `${API}/latest` : `${API}?per_page=100`, {
    headers: { Accept: "application/vnd.github+json", "User-Agent": "Freehand-desktop" },
    redirect: "error",
    signal: AbortSignal.timeout(20000),
  });
  if (response.status === 404 && stableLatest) return [];
  if (!response.ok) throw new Error("Release discovery failed");
  const data = await response.json();
  if (stableLatest) return [data];
  if (!Array.isArray(data)) throw new Error("Invalid release response");
  return data;
}

function latestRelease(releases, current, channel) {
  if (!semver.valid(current) || !["preview", "stable"].includes(channel)) throw new Error("Invalid update settings");
  return releases.filter((release) => {
    const version = typeof release.tag_name === "string" ? release.tag_name.slice(1) : "";
    return !release.draft && release.tag_name === `v${version}` && semver.valid(version) === version
      && (channel === "preview" || (!release.prerelease && !semver.prerelease(version)))
      && semver.gt(version, current);
  }).sort((a, b) => semver.rcompare(a.tag_name.slice(1), b.tag_name.slice(1)))[0] || null;
}

function installerNames(version, platform, arch, packageType) {
  if (platform === "darwin" && arch === "arm64") return [`Freehand-${version}-arm64.dmg`];
  if (platform === "darwin" && arch === "x64") return [`Freehand-${version}.dmg`];
  if (platform === "win32" && arch === "x64") return [`Freehand-Setup-${version}.exe`];
  if (platform === "linux" && arch === "x64") {
    if (packageType === "deb") return [`freehand-desktop_${version}_amd64.deb`];
    if (packageType === "rpm") return [`freehand-desktop-${version}.x86_64.rpm`];
    return [`Freehand-${version}.AppImage`];
  }
  return [];
}

function installerURL(release, platform, arch, packageType) {
  const names = installerNames(release.tag_name.slice(1), platform, arch, packageType);
  for (const name of names) {
    const url = `${RELEASES}/download/${release.tag_name}/${encodeURIComponent(name)}`;
    if (release.assets?.some((asset) => asset.name === name && asset.browser_download_url === url)) return url;
  }
  return null;
}

function windowsDigest(release, arch) {
  const url = installerURL(release, "win32", arch);
  const asset = url && release.assets.find((item) => item.browser_download_url === url
    && item.name === installerNames(release.tag_name.slice(1), "win32", arch)[0]);
  return /^sha256:[0-9a-f]{64}$/.test(asset?.digest) ? asset.digest.slice(7) : null;
}

async function verifyInstaller(file, digest) {
  const hash = createHash("sha256");
  for await (const chunk of createReadStream(file)) hash.update(chunk);
  if (hash.digest("hex") !== digest) throw new Error("GitHub installer digest mismatch");
}

// With autoInstallOnAppQuit=false, downloading the ZIP does not yet ask Squirrel to validate/stage it.
// Wait for the native confirmation before stopping the local service, without enabling install-on-quit.
function prepareMacInstall(nativeUpdater, timeoutMs = 120000) {
  return new Promise((resolve, reject) => {
    const finish = (error) => {
      clearTimeout(timer);
      nativeUpdater.removeListener("update-downloaded", done);
      nativeUpdater.removeListener("error", fail);
      if (error) reject(error); else resolve();
    };
    const done = () => finish(), fail = (error) => finish(error);
    const timer = setTimeout(() => fail(new Error("Native update validation timed out")), timeoutMs);
    nativeUpdater.once("update-downloaded", done);
    nativeUpdater.once("error", fail);
    try { nativeUpdater.checkForUpdates(); } catch (error) { fail(error); }
  });
}

function createUpdates({ currentVersion, channel, platform, arch, packageType, macSigned,
  getUpdater, showDialog, openExternal, callService, saveDrafts, prepareInstall, recoverService,
  t3Idle = async () => false,
  releases = (selectedChannel) => publishedReleases(selectedChannel, fetch, platform === "win32") }) {
  let pending = null, ready = null, autoUpdater = null, failed = false, prepared = false;
  let windowsInstaller;

  function updater() {
    if (!autoUpdater) {
      autoUpdater = getUpdater();
      autoUpdater.logger = null;
      autoUpdater.autoDownload = false;
      autoUpdater.autoInstallOnAppQuit = false;
      autoUpdater.allowPrerelease = channel === "preview";
      autoUpdater.channel = "latest";
      // Setting channel enables downgrades in electron-updater, so override it afterwards.
      autoUpdater.allowDowngrade = false;
      if (platform === "win32") {
        autoUpdater.disableDifferentialDownload = true;
        autoUpdater.disableWebInstaller = true;
      }
      autoUpdater.on("error", () => { failed = true; ready = null; });
    }
    return autoUpdater;
  }

  async function manual(release, reason) {
    const windows = platform === "win32";
    const url = windows ? null : installerURL(release, platform, arch, packageType);
    const instructions = windows ? "Open the official release page and verify the checksum before installing manually."
      : url ? "Download the installer for this computer, then install it manually."
        : "No matching installer was found. Open the release page to review supported platforms.";
    const answer = await showDialog({ type: "info", message: `Freehand ${release.tag_name.slice(1)} is available`,
      detail: `${reason}\n${instructions}`,
      buttons: [url ? "Open installer download" : "Open release page", "Later"], cancelId: 1 });
    if (answer.response !== 0) return { message: "Update postponed." };
    await openExternal(url || `${RELEASES}/tag/${release.tag_name}`);
    return { message: "Opened the official download. Finish tasks and close Freehand before replacing the app." };
  }

  async function install() {
    const release = ready;
    let stopped = false;
    const answer = await showDialog({ type: "info", message: `Freehand ${ready.tag_name.slice(1)} is ready`,
      detail: "Finish running tasks and close integrated terminals before installing."
        + (platform === "win32" ? " Close Freehand conversations in T3 as well." : ""),
      buttons: ["Restart and install", "Later"], cancelId: 1 });
    if (answer.response !== 0) return { message: "Update downloaded. Check for updates again when ready to install." };
    try {
      if (platform === "win32") {
        try { await verifyInstaller(windowsInstaller, windowsDigest(release, arch)); }
        catch (error) { ready = null; throw error; }
        if (!(await t3Idle())) return { message: "Close Freehand conversations in T3 before installing." };
      }
      const health = await callService("/api/ping");
      if (health.busy !== false) {
        return { message: "Finish running tasks and close integrated terminals before installing." };
      }
      if (platform === "darwin" && !prepared) {
        await prepareInstall();
        prepared = true;
      }
      if (failed || !ready) throw new Error("Update is no longer ready");
      await saveDrafts();
      await callService("/api/shutdown", {});
      stopped = true;
      updater().quitAndInstall(false, true);
      if (failed) throw new Error("Installer refused the update");
      return { message: "Restarting to install the update." };
    } catch {
      if (stopped) {
        try { await recoverService(); } catch { /* the existing Service Health panel offers recovery */ }
      }
      if (!ready) return manual(release,
        "Update verification or installation failed. No automatic update was installed.");
      return { message: "Installation could not start. Your update is kept; check Service Health and try again." };
    }
  }

  async function check(background) {
    if (ready) return background ? { message: "Update downloaded. Check for updates again when ready to install." }
      : install();
    const published = await releases(channel);
    const candidates = platform === "win32" && arch === "x64" ? published.filter((item) =>
      typeof item.tag_name === "string" && installerURL(item, platform, arch)) : published;
    const release = latestRelease(candidates, currentVersion, channel);
    if (!release) return { message: `You're up to date on the ${channel} channel.` };
    let accepted = false;
    const fallback = (reason) => background && !accepted ? { message: reason } : manual(release, reason);
    if ((platform === "darwin" && !macSigned) || (platform === "linux" && !["AppImage", "deb"].includes(packageType))
      || !installerNames(release.tag_name.slice(1), platform, arch, packageType).length) {
      return fallback(platform === "darwin"
        ? "This Mac build cannot install updates in place: a Developer ID signature is required."
        : "This package cannot install updates in place.");
    }
    const digest = platform === "win32" ? windowsDigest(release, arch) : null;
    if (platform === "win32" && !digest) return fallback("GitHub has not provided a verified installer checksum.");
    try {
      failed = false;
      const engine = updater();
      // Pin the metadata and downloads to the selected release, not GitHub's stable-only /latest redirect.
      engine.setFeedURL({ provider: "generic", url: `${RELEASES}/download/${release.tag_name}/`,
        channel: "latest", useMultipleRangeRequest: false });
      const found = await engine.checkForUpdates();
      if (!found || found.updateInfo.version !== release.tag_name.slice(1)) throw new Error("Missing update metadata");
      if (platform === "darwin" && found.updateInfo.freehandMacSigned !== true) {
        return manual(release, "This release is not marked Developer ID signed; automatic installation is disabled.");
      }
      const version = release.tag_name.slice(1);
      const expected = platform === "darwin"
        ? `Freehand-${version}${arch === "arm64" ? "-arm64" : ""}-mac.zip`
        : installerNames(version, platform, arch, packageType)[0];
      // MacUpdater otherwise permits an Intel fallback when a broken feed omits the Apple Silicon ZIP.
      if (!found.updateInfo.files?.some((file) => file.url === expected && typeof file.sha512 === "string")) {
        throw new Error("Missing update for this architecture and package");
      }
      if (platform === "win32" && (found.updateInfo.files.length !== 1 || found.updateInfo.packages
        || !/^[A-Za-z0-9+/]{86}==$/.test(found.updateInfo.files[0].sha512))) {
        throw new Error("Invalid Windows installer manifest");
      }
      if (found.isUpdateAvailable === false) {
        return fallback("This update cannot be installed automatically on this system.");
      }
      const answer = await showDialog({ type: "info", message: `Freehand ${found.updateInfo.version} is available`,
        detail: "Download the update? You will be asked again before restarting to install.",
        buttons: ["Download", "Later"], cancelId: 1 });
      if (answer.response !== 0) return { message: "Update postponed." };
      accepted = true;
      const downloaded = await engine.downloadUpdate();
      if (platform === "win32") {
        if (downloaded.length !== 1) throw new Error("Expected one Windows installer");
        await verifyInstaller(downloaded[0], digest);
        windowsInstaller = downloaded[0];
      }
      if (failed) throw new Error("Update download failed");
      ready = release;
      prepared = false;
    } catch {
      return fallback("Automatic update failed. Check your connection or use the official installer.");
    }
    return install();
  }

  return function checkUpdates(background = false) {
    if (!pending) pending = check(background).catch(() => ({
      message: "Update check failed. Check your connection and try again; no update was installed.",
    })).finally(() => { pending = null; });
    return pending;
  };
}

module.exports = { createUpdates, publishedReleases, latestRelease, installerNames, installerURL, prepareMacInstall };
