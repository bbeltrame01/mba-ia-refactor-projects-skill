const logger = require('../utils/logger');

/** Encaminha rejeições de handlers assíncronos para o error handler central. */
const asyncHandler = (handler) => (req, res, next) => Promise.resolve(handler(req, res, next)).catch(next);

// eslint-disable-next-line no-unused-vars
function errorHandler(err, _req, res, _next) {
    logger.error('Erro não tratado', { message: err.message });
    if (err.type === 'entity.parse.failed') return res.status(400).send('Bad Request');
    return res.status(500).send('Erro interno');
}

module.exports = { asyncHandler, errorHandler };
