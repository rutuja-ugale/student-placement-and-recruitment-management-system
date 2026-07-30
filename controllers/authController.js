exports.showRegister = (req, res) => {
    res.render("auth/register");
};

exports.showLogin = (req, res) => {
    res.render("auth/login");
};

exports.registerStudent = (req, res) => {

    const { name, email, password } = req.body;

    console.log(name);
    console.log(email);
    console.log(password);

    res.send("Student Registered Successfully");
};