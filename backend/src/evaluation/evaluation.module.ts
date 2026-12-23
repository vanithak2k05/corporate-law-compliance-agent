import { Module } from '@nestjs/common';
import { TypeOrmModule } from '@nestjs/typeorm';
import { EvaluationController } from './evaluation.controller';
import { EvalResult, EvalRun } from './evaluation.entities';
import { EvaluationService } from './evaluation.service';

@Module({
  imports: [TypeOrmModule.forFeature([EvalRun, EvalResult])],
  controllers: [EvaluationController],
  providers: [EvaluationService],
})
export class EvaluationModule {}
