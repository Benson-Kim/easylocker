"use client";

import { createCache, extractStyle, StyleProvider } from "@ant-design/cssinjs";
import { useServerInsertedHTML } from "next/navigation";
import { type ReactNode, useState } from "react";

const EMPTY_EXTRACT = '.data-ant-cssinjs-cache-path{content:"";}';

/** The stock registry cannot put a nonce on the server-rendered style tag, which our CSP needs. */
export function StyleRegistry({
  nonce,
  children,
}: {
  nonce: string | undefined;
  children: ReactNode;
}) {
  const [cache] = useState(createCache);
  useServerInsertedHTML(() => {
    const css = extractStyle(cache, { plain: true, once: true });
    if (css.includes(EMPTY_EXTRACT)) return null;
    return (
      <style
        id="antd-cssinjs"
        nonce={nonce}
        data-rc-order="prepend"
        data-rc-priority="-1000"
        dangerouslySetInnerHTML={{ __html: css }}
      />
    );
  });
  return (
    <StyleProvider cache={cache} layer>
      {children}
    </StyleProvider>
  );
}
