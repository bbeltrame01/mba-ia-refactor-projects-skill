module.exports = (db) => ({
    record: (action, tx = db) =>
        tx.run("INSERT INTO audit_logs (action, created_at) VALUES (?, datetime('now'))", [action]),
});
