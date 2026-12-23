"use strict";
var __decorate = (this && this.__decorate) || function (decorators, target, key, desc) {
    var c = arguments.length, r = c < 3 ? target : desc === null ? desc = Object.getOwnPropertyDescriptor(target, key) : desc, d;
    if (typeof Reflect === "object" && typeof Reflect.decorate === "function") r = Reflect.decorate(decorators, target, key, desc);
    else for (var i = decorators.length - 1; i >= 0; i--) if (d = decorators[i]) r = (c < 3 ? d(r) : c > 3 ? d(target, key, r) : d(target, key)) || r;
    return c > 3 && r && Object.defineProperty(target, key, r), r;
};
Object.defineProperty(exports, "__esModule", { value: true });
exports.AppModule = void 0;
const common_1 = require("@nestjs/common");
const config_1 = require("@nestjs/config");
const typeorm_1 = require("@nestjs/typeorm");
const common_module_1 = require("./common/common.module");
const companies_module_1 = require("./companies/companies.module");
const evaluation_module_1 = require("./evaluation/evaluation.module");
const health_module_1 = require("./health/health.module");
const research_module_1 = require("./research/research.module");
let AppModule = class AppModule {
};
exports.AppModule = AppModule;
exports.AppModule = AppModule = __decorate([
    (0, common_1.Module)({
        imports: [
            config_1.ConfigModule.forRoot({ isGlobal: true }),
            typeorm_1.TypeOrmModule.forRootAsync({
                inject: [config_1.ConfigService],
                useFactory: (config) => ({
                    type: 'postgres',
                    host: config.get('POSTGRES_HOST', 'postgres'),
                    port: Number(config.get('POSTGRES_PORT', '5432')),
                    username: config.get('POSTGRES_USER', 'compliance'),
                    password: config.get('POSTGRES_PASSWORD', 'compliance'),
                    database: config.get('POSTGRES_DB', 'compliance'),
                    autoLoadEntities: true,
                    synchronize: false,
                    retryAttempts: 20,
                    retryDelay: 3000,
                    logging: config.get('TYPEORM_LOGGING', 'false') === 'true',
                }),
            }),
            common_module_1.CommonModule,
            companies_module_1.CompaniesModule,
            research_module_1.ResearchModule,
            evaluation_module_1.EvaluationModule,
            health_module_1.HealthModule,
        ],
    })
], AppModule);
//# sourceMappingURL=app.module.js.map