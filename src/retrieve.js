// Person 2: retrieval from local records, every match keeps its record id
const { searchHistory } = require("./tools");

const retrieve = ({ equipmentId, symptom }) => {
  const records = searchHistory(equipmentId).filter((h) => h.symptom === symptom);
  return { records, sources: records.map((r) => r.id) };
};

module.exports = { retrieve };
