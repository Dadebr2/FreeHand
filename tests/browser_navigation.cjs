const test = require("node:test");
const assert = require("node:assert/strict");
const { browse, mergeRequest } = require("../desktop/navigation");
const origin = "https://example.org";
test("GitLab reader only constructs a project MR endpoint", () => {
  assert.deepEqual(mergeRequest(origin + "/org/sub/repo/-/merge_requests/13"), {
    host: "example.org", route: "projects/org%2Fsub%2Frepo/merge_requests/13",
  });
  for (const bad of ["http://example.org", "https://me@example.org", origin + ":9000"])
    assert.throws(() => mergeRequest(bad + "/g/p/-/merge_requests/1"));
  assert.throws(() => mergeRequest(origin + "/g/p/-/merge_requests/1?query=1"));
});
function fixture() {
  const visited = [origin + "/"];
  const web = {
    getURL: () => visited.at(-1), isLoading: () => false,
    loadURL: async url => visited.push(url),
    executeJavaScriptInIsolatedWorld: async () => ({
      title: "sample", text: "source", links: [
        ["No", "https://other.example/"], ["No", origin + "/logout"], ["No", origin + "/?token=test"],
        ["No", "javascript:void(0)"], ["Read", origin + "/docs"], ["No", "https://u:p@example.org/path"],
      ],
    }),
  };
  return { web, visited };
}
test("agent autonomously follows only a same-origin numbered link", async () => {
  const { web, visited } = fixture();
  const result = await browse(web, origin, async ({ links }) => {
    assert.deepEqual(links, ["Read /docs"]);
    return { order: [1] };
  }, () => {}, new AbortController().signal);
  assert.equal(result.pages.length, 2);
  assert.deepEqual(visited, [origin + "/", origin + "/docs"]);
});
test("stop and invalid choices prevent navigation", async () => {
  const { web, visited } = fixture();
  const controller = new AbortController();
  await assert.rejects(browse(web, origin, async () => ({ order: [13] }), () => {}, controller.signal));
  await assert.rejects(browse(web, origin, async () => {
    controller.abort();
    return { order: [1] };
  }, () => {}, controller.signal));
  assert.equal(visited.length, 1);
});
