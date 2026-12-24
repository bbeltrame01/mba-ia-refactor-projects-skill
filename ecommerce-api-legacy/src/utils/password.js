const crypto = require('crypto');

const KEY_LENGTH = 64;

function hashPassword(password) {
    const salt = crypto.randomBytes(16).toString('hex');
    const hash = crypto.scryptSync(password, salt, KEY_LENGTH).toString('hex');
    return `${salt}:${hash}`;
}

function verifyPassword(password, stored) {
    const [salt, hash] = String(stored).split(':');
    if (!salt || !hash) return false;
    const given = crypto.scryptSync(password, salt, KEY_LENGTH);
    const expected = Buffer.from(hash, 'hex');
    return given.length === expected.length && crypto.timingSafeEqual(given, expected);
}

module.exports = { hashPassword, verifyPassword };
