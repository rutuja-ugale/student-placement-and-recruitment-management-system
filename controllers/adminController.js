const db = require("../config/db");

exports.dashboard = (req, res) => {

    const dashboardData = {};

    db.query("SELECT COUNT(*) total FROM students", (err, students) => {

        if (err) return res.send(err);

        dashboardData.students = students[0].total;

        db.query("SELECT COUNT(*) total FROM companies", (err, companies) => {

            if (err) return res.send(err);

            dashboardData.companies = companies[0].total;

            db.query("SELECT COUNT(*) total FROM jobs", (err, jobs) => {

                if (err) return res.send(err);

                dashboardData.jobs = jobs[0].total;

                db.query("SELECT COUNT(*) total FROM applications", (err, applications) => {

                    if (err) return res.send(err);

                    dashboardData.applications = applications[0].total;

                    db.query("SELECT COUNT(*) total FROM interviews", (err, interviews) => {

                        if (err) return res.send(err);

                        dashboardData.interviews = interviews[0].total;

                        db.query("SELECT COUNT(*) total FROM placements", (err, placements) => {

                            if (err) return res.send(err);

                            dashboardData.placements = placements[0].total;

                            res.render("admin/dashboard", {
                                dashboardData
                            });

                        });

                    });

                });

            });

        });

    });
};


exports.viewStudents = (req, res) => {

    const sql = `
        SELECT
            students.student_id,
            students.first_name,
            students.last_name,
            students.mobile,
            students.course,
            students.branch,
            users.email
        FROM students
        JOIN users
        ON students.user_id = users.id
    `;

    db.query(sql, (err, result) => {

        if (err) {
            return res.send(err);
        }

        console.log(result); 

        res.render("admin/students", {
            students: result
        });

    });

};

