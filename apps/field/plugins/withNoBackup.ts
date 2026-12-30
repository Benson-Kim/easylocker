import { mkdirSync, writeFileSync } from "node:fs";
import { join } from "node:path";

import {
  AndroidConfig,
  type ConfigPlugin,
  withAndroidManifest,
  withDangerousMod,
} from "expo/config-plugins";

const DOMAINS = [
  "root",
  "file",
  "database",
  "sharedpref",
  "external",
  "device_root",
  "device_file",
  "device_database",
  "device_sharedpref",
];

const excludeEverything = DOMAINS.map((domain) => `<exclude domain="${domain}" path="."/>`).join(
  "\n    ",
);

const RULES = {
  field_backup_rules: `<?xml version="1.0" encoding="utf-8"?>
<full-backup-content>
    ${excludeEverything}
</full-backup-content>
`,
  field_data_extraction_rules: `<?xml version="1.0" encoding="utf-8"?>
<data-extraction-rules>
  <cloud-backup>
    ${excludeEverything}
  </cloud-backup>
  <device-transfer>
    ${excludeEverything}
  </device-transfer>
</data-extraction-rules>
`,
};

/**
 * Keeps the event log, its key and the pairing on the phone that made them. Since Android 12,
 * `allowBackup: false` no longer stops a transfer from phone to phone; only these rules do.
 */
const withNoBackup: ConfigPlugin = (config) => {
  const withRules = withDangerousMod(config, [
    "android",
    (mod) => {
      const folder = join(mod.modRequest.platformProjectRoot, "app/src/main/res/xml");
      mkdirSync(folder, { recursive: true });
      for (const [name, rules] of Object.entries(RULES)) {
        writeFileSync(join(folder, `${name}.xml`), rules);
      }
      return mod;
    },
  ]);
  return withAndroidManifest(withRules, (mod) => {
    const application = AndroidConfig.Manifest.getMainApplicationOrThrow(mod.modResults);
    application.$["android:allowBackup"] = "false";
    application.$["android:fullBackupContent"] = "@xml/field_backup_rules";
    Object.assign(application.$, {
      "android:dataExtractionRules": "@xml/field_data_extraction_rules",
    });
    return mod;
  });
};

export default withNoBackup;
