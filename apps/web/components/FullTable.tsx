import type { TableColumnType } from "antd";
import type { CSSProperties, ReactNode } from "react";

import styles from "./FullTable.module.css";

/** What a column may ask for here. The names are Ant's, so a column reads the same everywhere. */
export type Column<Row> = Pick<
  TableColumnType<Row>,
  "key" | "title" | "dataIndex" | "width" | "align" | "className" | "render"
>;

export interface RowsTableProps<Row extends { key: string }> {
  label: string;
  className: string | undefined;
  columns: readonly Column<Row>[];
  rows: readonly Row[];
}

const placed = ({ align }: Pick<Column<never>, "align">): CSSProperties | undefined =>
  align ? { textAlign: align } : undefined;

function cellOf<Row extends object>({ dataIndex, render }: Column<Row>, row: Row, index: number) {
  const value = dataIndex === undefined ? undefined : row[dataIndex as keyof Row];
  return render ? (render(value, row, index) as ReactNode) : (value as ReactNode);
}

/**
 * A plain table. Ant's own measures scrollbars with a style element that our content policy
 * refuses, and nothing here needs its sorting, its fixed parts or its weight.
 */
export default function FullTable<Row extends { key: string }>(props: RowsTableProps<Row>) {
  const { label, className = "", columns, rows } = props;
  return (
    <div className={`${styles.frame} ${className}`}>
      <table aria-label={label}>
        <thead>
          <tr>
            {columns.map((column) => (
              <th
                key={column.key}
                scope="col"
                className={column.className}
                style={{ width: column.width, ...placed(column) }}
              >
                {column.title as ReactNode}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((row, index) => (
            <tr key={row.key}>
              {columns.map((column) => (
                <td key={column.key} className={column.className} style={placed(column)}>
                  {cellOf(column, row, index)}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
