module.exports = (db) => ({
    create: async (userId, courseId, tx = db) => {
        const result = await tx.run('INSERT INTO enrollments (user_id, course_id) VALUES (?, ?)', [userId, courseId]);
        return result.lastID;
    },

    /** Linhas curso × matrícula × aluno × pagamento em uma única query (sem N+1). */
    listFinancialRows: () => db.all(
        `SELECT c.id AS course_id, c.title AS course_title, e.id AS enrollment_id,
                u.name AS student_name, p.amount AS amount, p.status AS payment_status
           FROM courses c
           LEFT JOIN enrollments e ON e.course_id = c.id
           LEFT JOIN users u ON u.id = e.user_id
           LEFT JOIN payments p ON p.enrollment_id = e.id
          ORDER BY c.id, e.id`),
});
