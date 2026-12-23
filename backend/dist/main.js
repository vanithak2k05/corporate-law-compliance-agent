"use strict";
Object.defineProperty(exports, "__esModule", { value: true });
require("reflect-metadata");
const common_1 = require("@nestjs/common");
const core_1 = require("@nestjs/core");
const swagger_1 = require("@nestjs/swagger");
const app_module_1 = require("./app.module");
async function bootstrap() {
    const app = await core_1.NestFactory.create(app_module_1.AppModule, { cors: true });
    app.setGlobalPrefix('api');
    app.useGlobalPipes(new common_1.ValidationPipe({
        whitelist: true,
        forbidNonWhitelisted: true,
        transform: true,
        transformOptions: { enableImplicitConversion: false },
    }));
    const config = new swagger_1.DocumentBuilder()
        .setTitle('Corporate Law Research & Compliance Intelligence API')
        .setDescription('Company profiles, multi-agent research runs with claim-level citations, ' +
        'and the evaluation benchmark.')
        .setVersion('1.0.0')
        .build();
    swagger_1.SwaggerModule.setup('api/docs', app, swagger_1.SwaggerModule.createDocument(app, config));
    const port = Number(process.env.PORT ?? 3001);
    await app.listen(port, '0.0.0.0');
    new common_1.Logger('bootstrap').log(`Backend listening on :${port} (docs at /api/docs)`);
}
bootstrap();
//# sourceMappingURL=main.js.map