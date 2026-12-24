const sqlite3 = require('sqlite3').verbose();

/**
 * Conexão SQLite única, criada na composition root e injetada nos models.
 * As escritas multi-passo usam `transaction`, que serializa as transações para
 * que requisições concorrentes não se misturem na mesma conexão.
 */
function createDatabase(path) {
    const db = new sqlite3.Database(path);
    let queue = Promise.resolve();

    const run = (sql, params = []) => new Promise((resolve, reject) => {
        db.run(sql, params, function (err) {
            if (err) return reject(err);
            resolve({ lastID: this.lastID, changes: this.changes });
        });
    });
    const get = (sql, params = []) => new Promise((resolve, reject) => {
        db.get(sql, params, (err, row) => (err ? reject(err) : resolve(row)));
    });
    const all = (sql, params = []) => new Promise((resolve, reject) => {
        db.all(sql, params, (err, rows) => (err ? reject(err) : resolve(rows)));
    });

    const transaction = (work) => {
        const result = queue.then(async () => {
            await run('BEGIN');
            try {
                const value = await work({ run, get, all });
                await run('COMMIT');
                return value;
            } catch (error) {
                await run('ROLLBACK');
                throw error;
            }
        });
        queue = result.catch(() => {});
        return result;
    };

    return { run, get, all, transaction, close: () => db.close() };
}

module.exports = { createDatabase };
