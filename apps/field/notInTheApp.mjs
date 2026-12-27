/** Metro cannot open these files, so no build of the app can hold the preview or its made-up data. */
export const notInTheApp =
  /[\\/]apps[\\/]field[\\/](?:preview[\\/]|src[\\/]offline[\\/]testing[\\/]|.*\.test\.tsx?$)/;
