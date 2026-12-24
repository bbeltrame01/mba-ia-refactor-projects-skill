const express = require('express');
const requireAdmin = require('../middlewares/auth');
const { asyncHandler } = require('../middlewares/errorHandler');

/** View: apenas mapeia método + URL para os controllers. */
module.exports = ({ controllers, settings }) => {
    const router = express.Router();
    const adminOnly = requireAdmin(settings.adminToken);

    router.post('/api/checkout', asyncHandler(controllers.checkout.checkout));
    router.get('/api/admin/financial-report', adminOnly, asyncHandler(controllers.admin.financialReport));
    router.delete('/api/users/:id', adminOnly, asyncHandler(controllers.admin.deleteUser));

    return router;
};
