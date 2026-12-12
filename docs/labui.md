# Model Lab web panel / Laboratório de modelos

The panel uses Brazilian Portuguese for document language `pt` or `pt-*` and English otherwise. Model IDs, connection
names, task keys and responses appear as received. **How to use** explains the basic workflow in the panel.

1. Select a saved connection and enter a model ID or load its catalog. A catalog lookup can contact the provider.
2. Save a profile. Leave the task key blank for the project default, or enter a key for a named task profile.
3. In **New session from a profile**, select a saved profile and check the model shown below it. Click **Start new
   session**. The action uses the saved choice independently of the model editor and does not send a message.

The corresponding controls in Portuguese are **Salvar perfil**, **Nova sessão com perfil** and **Iniciar nova sessão**.
Tab and Shift+Tab navigate the modal; Escape closes it. Availability tests send a fixed short prompt after confirmation.
Comparisons require confirmation of the text and destinations; changing either clears it. Both catalog actions require
confirmation because either can reach the service. Open, edit, save and start do not dispatch a probe or comparison.

## Host integration

Load `model-lab.css` and `model-lab.js` with the other web assets. Pass both captured callbacks when opening the panel:

    window.FreehandModelLab.open(call, startProfile);

- `call(action, payload)` uses the existing Model Lab dispatch, scoped to the project and optional session captured
  when opening the panel. See [models.md](models.md) for dispatch and transport details.
- `await startProfile(taskString)` creates and opens a new session in the captured project. It receives `""` for the
  saved project profile or the exact saved task key. Resolve that saved profile at creation time and reject if it
  disappeared, so the session cannot silently use another model or connection. Show any chosen fallback before the
  first message. Return `true` after opening the session or `false` if the person dismisses fallback confirmation.
  The host may show its own modal while the callback runs. The lab closes only on `true`. A cancellation or a thrown
  error leaves the lab open with the selected profile ready to retry.
  A host can omit the callback to offer editing and inspection without session creation.

Run the offline DOM harness with `node --test tests/web_model_lab.js` from the repository root. It stubs all calls and
checks English and Portuguese, session creation and confirmation before service requests.
