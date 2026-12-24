/** Acesso a dados de usuários. `db` pode ser a conexão ou o executor de uma transação. */
module.exports = (db) => ({
    findByEmail: (email, tx = db) => tx.get('SELECT id FROM users WHERE email = ?', [email]),

    create: async ({ name, email, passwordHash }, tx = db) => {
        const result = await tx.run('INSERT INTO users (name, email, pass) VALUES (?, ?, ?)',
            [name, email, passwordHash]);
        return result.lastID;
    },

    /** Remove o usuário e, em cascata, suas matrículas e pagamentos. */
    deleteCascade: (userId) => db.transaction(async (tx) => {
        await tx.run(
            'DELETE FROM payments WHERE enrollment_id IN (SELECT id FROM enrollments WHERE user_id = ?)', [userId]);
        await tx.run('DELETE FROM enrollments WHERE user_id = ?', [userId]);
        await tx.run('DELETE FROM users WHERE id = ?', [userId]);
    }),
});
