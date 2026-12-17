const express = require("express");
const path = require("path");
require("dotenv").config();
const morgan = require("morgan");
const apiRouter = require("./routes/api");

const app = express();
app.use(morgan("dev"));
app.use(express.json());
app.use(express.static(path.join(__dirname, "public")));
app.use("/api", apiRouter);

app.use((err, req, res, next) => {
  const statusCode = err.status || 500;
  res.status(statusCode).json({
    error: true,
    message: err.message || "Server Error",
    statusCode,
  });
});

const PORT = process.env.PORT || 3000;
// localhost only: there is no authentication
app.listen(PORT, "127.0.0.1", () => console.log(`http://localhost:${PORT}`));
