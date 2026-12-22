// Placeholder for the Genie agent. Step 6 replaces this with a streaming call
// to the backend agent that uses the same MCP tools as external assistants.
const sleep = (ms) => new Promise((resolve) => setTimeout(resolve, ms));

export async function askGenie() {
  await sleep(700);
  return "I can't search menus or place orders yet because the Twiggy tools aren't connected to this chat. Once they are, I'll handle requests like this one.";
}
