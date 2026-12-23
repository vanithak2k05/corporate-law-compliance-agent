import { Module } from '@nestjs/common';
import { ConfigModule, ConfigService } from '@nestjs/config';
import { TypeOrmModule } from '@nestjs/typeorm';
import { CommonModule } from './common/common.module';
import { CompaniesModule } from './companies/companies.module';
import { EvaluationModule } from './evaluation/evaluation.module';
import { HealthModule } from './health/health.module';
import { ResearchModule } from './research/research.module';

@Module({
  imports: [
    ConfigModule.forRoot({ isGlobal: true }),
    TypeOrmModule.forRootAsync({
      inject: [ConfigService],
      useFactory: (config: ConfigService) => ({
        type: 'postgres' as const,
        host: config.get<string>('POSTGRES_HOST', 'postgres'),
        port: Number(config.get<string>('POSTGRES_PORT', '5432')),
        username: config.get<string>('POSTGRES_USER', 'compliance'),
        password: config.get<string>('POSTGRES_PASSWORD', 'compliance'),
        database: config.get<string>('POSTGRES_DB', 'compliance'),
        autoLoadEntities: true,
        // db/init.sql is the single source of truth for the schema.
        // Letting TypeORM synchronise would silently diverge from it.
        synchronize: false,
        retryAttempts: 20,
        retryDelay: 3000,
        logging: config.get('TYPEORM_LOGGING', 'false') === 'true',
      }),
    }),
    CommonModule,
    CompaniesModule,
    ResearchModule,
    EvaluationModule,
    HealthModule,
  ],
})
export class AppModule {}
