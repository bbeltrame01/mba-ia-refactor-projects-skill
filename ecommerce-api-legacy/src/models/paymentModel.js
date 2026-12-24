module.exports = (db) => ({
    create: (enrollmentId, amount, status, tx = db) =>
        tx.run('INSERT INTO payments (enrollment_id, amount, status) VALUES (?, ?, ?)', [enrollmentId, amount, status]),
});
