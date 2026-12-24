module.exports = (db) => ({
    findActiveById: (courseId, tx = db) =>
        tx.get('SELECT * FROM courses WHERE id = ? AND active = 1', [courseId]),
});
