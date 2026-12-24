const crypto = require('crypto');
const { hashPassword } = require('../utils/password');
const logger = require('../utils/logger');

const PAYMENT_STATUS = { PAID: 'PAID', DENIED: 'DENIED' };

/** Simula o gateway: cartões iniciados pelo prefixo configurado são aprovados. */
function authorizePayment(cardNumber, settings) {
    logger.info('Processando pagamento', { cardLast4: cardNumber.slice(-4) });
    return cardNumber.startsWith(settings.approvedCardPrefix) ? PAYMENT_STATUS.PAID : PAYMENT_STATUS.DENIED;
}

module.exports = ({ db, models, settings }) => ({
    checkout: async (req, res) => {
        const body = req.body || {};
        const { usr: name, eml: email, pwd: password, c_id: courseId, card: cardNumber } = body;

        if (!name || !email || !courseId || !cardNumber || typeof cardNumber !== 'string') {
            return res.status(400).send('Bad Request');
        }

        const course = await models.course.findActiveById(courseId);
        if (!course) return res.status(404).send('Curso não encontrado');

        if (authorizePayment(cardNumber, settings) === PAYMENT_STATUS.DENIED) {
            return res.status(400).send('Pagamento recusado');
        }

        const enrollmentId = await db.transaction(async (tx) => {
            const existing = await models.user.findByEmail(email, tx);
            const userId = existing
                ? existing.id
                : await models.user.create({
                    name,
                    email,
                    passwordHash: hashPassword(password || crypto.randomBytes(16).toString('hex')),
                }, tx);

            const newEnrollmentId = await models.enrollment.create(userId, courseId, tx);
            await models.payment.create(newEnrollmentId, course.price, PAYMENT_STATUS.PAID, tx);
            await models.audit.record(`Checkout curso ${courseId} por ${userId}`, tx);
            return newEnrollmentId;
        });

        return res.status(200).json({ msg: 'Sucesso', enrollment_id: enrollmentId });
    },
});
