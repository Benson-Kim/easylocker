import type { ConfigProviderProps } from "antd";
import enGB from "antd/locale/en_GB";

import { swahiliAntLocale } from "./antLocaleSw";
import type { Language } from "./translate";

type AntLocale = NonNullable<ConfigProviderProps["locale"]>;

export const antLocales: Record<Language, AntLocale> = { en: enGB, sw: swahiliAntLocale };
