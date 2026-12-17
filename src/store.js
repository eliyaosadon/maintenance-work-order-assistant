// Person 1: state management. One JSON file, written atomically.
const fs = require("fs");
const path = require("path");
const { knowledge } = require("./knowledge");

const stateFile = () =>
  process.env.STATE_FILE || path.join(__dirname, "../data/state.json");

const load = () => {
  if (!fs.existsSync(stateFile())) {
    return { requests: {}, workOrders: {}, inventory: { ...knowledge.inventory } };
  }
  return JSON.parse(fs.readFileSync(stateFile(), "utf8"));
};

const save = (state) => {
  const tmp = `${stateFile()}.tmp`;
  fs.writeFileSync(tmp, JSON.stringify(state, null, 2));
  fs.renameSync(tmp, stateFile());
};

const saveRequest = (request) => {
  const state = load();
  state.requests[request.id] = request;
  save(state);
  return request;
};

module.exports = { load, save, saveRequest };
