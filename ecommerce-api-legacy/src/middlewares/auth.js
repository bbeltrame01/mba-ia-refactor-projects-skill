const crypto = require('crypto');

/** Exige o header X-Admin-Token igual a ADMIN_TOKEN. Sem ADMIN_TOKEN, bloqueia sempre. */
module.exports = (adminToken) => (req, res, next) => {
    const expected = Buffer.from(adminToken || '');
    const given = Buffer.from(req.get('X-Admin-Token') || '');
    if (!expected.length || given.length !== expected.length || !crypto.timingSafeEqual(given, expected)) {
        return res.status(401).json({ error: 'Unauthorized' });
    }
    return next();
};
