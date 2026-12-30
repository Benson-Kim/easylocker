import { demoEn } from "../../lib/i18n/demo.en";
import { demoSw } from "../../lib/i18n/demo.sw";
import { demoStaffEn } from "../../lib/i18n/demoStaff.en";
import { demoStaffSw } from "../../lib/i18n/demoStaff.sw";
import { addMessages } from "../../lib/i18n/translate";

addMessages({ en: demoEn, sw: demoSw });
addMessages({ en: demoStaffEn, sw: demoStaffSw });
