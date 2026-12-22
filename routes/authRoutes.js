const express = require("express");
const router = express.Router();
const authController = require("../controllers/authController");

// Register Page
router.get("/register", authController.showRegister);

// Register Form Submit
router.post("/register", authController.registerStudent);

// Login Page
router.get("/login", authController.showLogin);

module.exports = router;