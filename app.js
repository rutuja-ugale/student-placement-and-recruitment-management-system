const express = require("express");
const path = require("path");
const db = require("./config/db");
const authRoutes = require("./routes/authRoutes");
const adminRoutes = require("./routes/adminRoutes");
const app = express();
const PORT = 3000;

// Body Parser
app.use(express.urlencoded({ extended: true }));
app.use(express.json());
app.use("/", authRoutes);
app.use("/admin", adminRoutes);

// View Engine
app.set("view engine", "ejs");
app.set("views", path.join(__dirname, "views"));

// Static Folder
app.use(express.static(path.join(__dirname, "public")));

// Home Page
app.get("/", (req, res) => {
    res.render("index");
});

// Login Page
app.get("/login", (req, res) => {
    res.render("auth/login");
});

// Login Form Submit
app.post("/login", (req, res) => {

    const { email, password, role } = req.body;

    console.log("Email :", email);
    console.log("Password :", password);
    console.log("Role :", role);

    res.send("Login Successfully");

});

app.listen(PORT, () => {
    console.log(`Server running at http://localhost:${PORT}`);
});