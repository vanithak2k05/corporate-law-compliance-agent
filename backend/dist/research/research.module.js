"use strict";
var __decorate = (this && this.__decorate) || function (decorators, target, key, desc) {
    var c = arguments.length, r = c < 3 ? target : desc === null ? desc = Object.getOwnPropertyDescriptor(target, key) : desc, d;
    if (typeof Reflect === "object" && typeof Reflect.decorate === "function") r = Reflect.decorate(decorators, target, key, desc);
    else for (var i = decorators.length - 1; i >= 0; i--) if (d = decorators[i]) r = (c < 3 ? d(r) : c > 3 ? d(target, key, r) : d(target, key)) || r;
    return c > 3 && r && Object.defineProperty(target, key, r), r;
};
Object.defineProperty(exports, "__esModule", { value: true });
exports.ResearchModule = void 0;
const common_1 = require("@nestjs/common");
const typeorm_1 = require("@nestjs/typeorm");
const company_entity_1 = require("../companies/company.entity");
const research_controller_1 = require("./research.controller");
const research_entities_1 = require("./research.entities");
const research_service_1 = require("./research.service");
let ResearchModule = class ResearchModule {
};
exports.ResearchModule = ResearchModule;
exports.ResearchModule = ResearchModule = __decorate([
    (0, common_1.Module)({
        imports: [
            typeorm_1.TypeOrmModule.forFeature([
                research_entities_1.ResearchRun, research_entities_1.Source, research_entities_1.EvidenceChunk, research_entities_1.Finding, research_entities_1.SummaryClaim, research_entities_1.Citation, company_entity_1.Company,
            ]),
        ],
        controllers: [research_controller_1.ResearchController],
        providers: [research_service_1.ResearchService],
        exports: [research_service_1.ResearchService],
    })
], ResearchModule);
//# sourceMappingURL=research.module.js.map