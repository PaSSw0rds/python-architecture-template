const hello = document.querySelector("#hello");
const greeting = document.querySelector("#greeting");
const form = document.querySelector("#tasks");
const result = document.querySelector("#result");
hello.addEventListener("click", async () => {
  hello.disabled = true;
  greeting.textContent = "Loading…";
  try {
    const response = await fetch("/api/hello");
    if (!response.ok) throw new Error("Unable to get greeting.");
    greeting.textContent = (await response.json()).message;
  } catch (error) { greeting.textContent = error.message; }
  finally { hello.disabled = false; }
});
form.addEventListener("submit", async (event) => {
  event.preventDefault();
  const button = form.querySelector("button");
  button.disabled = true;
  result.textContent = "Creating…";
  try {
    const fields = new FormData(form);
    const response = await fetch("/api/tasks", {
      method: "POST", headers: {"Content-Type": "application/json"},
      body: JSON.stringify({workspace_id: fields.get("workspace_id"), title: fields.get("title")})
    });
    const body = await response.json();
    if (response.ok) result.textContent = JSON.stringify(body.task, null, 2);
    else if (response.status === 409) result.textContent = "A task with this title already exists in this workspace.";
    else if (response.status === 422) result.textContent = typeof body.detail === "string" ? body.detail : "Check the workspace and title.";
    else result.textContent = "Unable to create task. Please try again.";
  } catch { result.textContent = "Request failed. Check your connection and try again."; }
  finally { button.disabled = false; }
});
