const express = require('express');
const settings = require('./config/settings');
const { createDatabase } = require('./database/connection');
const { initDatabase } = require('./database/schema');
const { errorHandler } = require('./middlewares/errorHandler');
const createRoutes = require('./routes');
const logger = require('./utils/logger');

/** Composition root: conexão -> models -> controllers -> rotas -> error handler. */
async function createApp() {
    const db = createDatabase(settings.dbPath);
    await initDatabase(db);

    const models = {
        user: require('./models/userModel')(db),
        course: require('./models/courseModel')(db),
        enrollment: require('./models/enrollmentModel')(db),
        payment: require('./models/paymentModel')(db),
        audit: require('./models/auditModel')(db),
    };
    const controllers = {
        checkout: require('./controllers/checkoutController')({ db, models, settings }),
        admin: require('./controllers/adminController')({ models }),
    };

    const app = express();
    app.use(express.json());
    app.use(createRoutes({ controllers, settings }));
    app.use(errorHandler);
    return app;
}

if (require.main === module) {
    createApp()
        .then((app) => app.listen(settings.port, () => {
            logger.info(`Frankenstein LMS rodando na porta ${settings.port}...`);
        }))
        .catch((err) => {
            logger.error('Falha ao iniciar', { message: err.message });
            process.exit(1);
        });
}

module.exports = { createApp };
