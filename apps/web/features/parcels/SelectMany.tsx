"use client";

import { Select } from "antd";

import type { FieldControl } from "../../components/Field";

export interface SelectManyProps<Value extends string> {
  control: FieldControl;
  chosen: readonly Value[];
  options: { value: Value; label: string }[];
  placeholder: string;
  isDisabled: boolean;
  onChoose: (chosen: Value[]) => void;
}

export default function SelectMany<Value extends string>(props: SelectManyProps<Value>) {
  const { control, chosen, options, placeholder, isDisabled, onChoose } = props;
  return (
    <Select<Value[]>
      {...control}
      mode="multiple"
      allowClear
      maxTagCount="responsive"
      showSearch={false}
      disabled={isDisabled}
      placeholder={placeholder}
      value={[...chosen]}
      onChange={onChoose}
      options={options}
    />
  );
}
