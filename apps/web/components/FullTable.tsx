"use client";

import { Table, type TableProps } from "antd";

export interface RowsTableProps<Row extends { key: string }> {
  label: string;
  className: string | undefined;
  columns: NonNullable<TableProps<Row>["columns"]>;
  rows: readonly Row[];
}

export default function FullTable<Row extends { key: string }>(props: RowsTableProps<Row>) {
  const { label, className = "", columns, rows } = props;
  return (
    <Table<Row>
      className={className}
      aria-label={label}
      columns={columns}
      dataSource={rows}
      rowKey="key"
      pagination={false}
    />
  );
}
