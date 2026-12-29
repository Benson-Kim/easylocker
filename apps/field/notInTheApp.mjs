/** Metro cannot open these files, so no build of the app can hold the demo, the preview or a fake. */
export const notInTheApp =
  /[\\/]apps[\\/]field[\\/](?:demo[\\/]|preview[\\/]|src[\\/]offline[\\/]testing[\\/]|.*\.test\.tsx?$)/;

/** The demo may use the fakes and the made-up work. It cannot start the way the real app does. */
export const notInTheDemo =
  /[\\/]apps[\\/]field[\\/](?:index\.ts$|App\.tsx$|preview[\\/](?!sample(?:[\\/]|$))|.*\.test\.tsx?$)/;
