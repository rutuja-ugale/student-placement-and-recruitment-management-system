const express = require("express");
const router = express.Router();

const adminController = require("../controllers/adminController");

router.get("/dashboard", adminController.dashboard);
router.get("/students", adminController.viewStudents);


module.exports = router;