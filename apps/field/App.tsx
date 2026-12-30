import { Text, View } from "react-native";

import { syncLabel } from "./src/syncLabel";

export default function App() {
  return (
    <View style={{ flex: 1, alignItems: "center", justifyContent: "center" }}>
      <Text>EasyLocker Field</Text>
      <Text>{syncLabel(0)}</Text>
    </View>
  );
}
