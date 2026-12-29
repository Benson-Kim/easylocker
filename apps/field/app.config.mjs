import { isDemo } from "./variant.mjs";

/** The demo speaks to nobody, so it does not even ask for the right to. */
const NO_NETWORK = "android.permission.INTERNET";

export default ({ config }) => {
  if (!isDemo) return config;
  const { android } = config;
  return {
    ...config,
    name: `${config.name} DEMO`,
    slug: `${config.slug}-demo`,
    android: {
      ...android,
      package: `${android.package}.demo`,
      blockedPermissions: [...android.blockedPermissions, NO_NETWORK],
    },
  };
};
