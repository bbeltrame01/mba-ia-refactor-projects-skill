module.exports = ({ models }) => ({
    financialReport: async (_req, res) => {
        const rows = await models.enrollment.listFinancialRows();
        const report = [];
        const byCourse = new Map();

        for (const row of rows) {
            if (!byCourse.has(row.course_id)) {
                const entry = { course: row.course_title, revenue: 0, students: [] };
                byCourse.set(row.course_id, entry);
                report.push(entry);
            }
            if (row.enrollment_id === null) continue;

            const entry = byCourse.get(row.course_id);
            if (row.payment_status === 'PAID') entry.revenue += row.amount;
            entry.students.push({
                student: row.student_name !== null ? row.student_name : 'Unknown',
                paid: row.amount !== null ? row.amount : 0,
            });
        }
        return res.json(report);
    },

    deleteUser: async (req, res) => {
        const userId = Number(req.params.id);
        if (!Number.isInteger(userId)) return res.status(400).send('Bad Request');

        await models.user.deleteCascade(userId);
        return res.send('Usuário deletado junto com suas matrículas e pagamentos.');
    },
});
