const test = require("node:test");
const { scenarios, reset } = require("./scenarios");

for (const [name, run] of scenarios) {
  test(name, async () => {
    reset();
    await run();
  });
}
