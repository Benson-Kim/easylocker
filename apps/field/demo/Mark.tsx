import { useState } from "react";
import { Modal, Pressable, ScrollView, View } from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";

import { CODE, DIGITS } from "../preview/sample/grants";
import { color, size, space } from "../src/theme/tokens";
import { Button, Card, Facts, Notice, Words } from "../src/ui/basics";
import { inGroups } from "../src/ui/parts";
import { SELLER_ANSWERS_AFTER_MS, SIGN_IN_CODE } from "./server";
import { LABELS, RIDERS_SQUARE, SHOP_NUMBERS } from "./world";

/** On top of every page, so that nobody takes the demo for the real app, or its parcels for real. */
export function Mark(props: {
  readonly onShow: (label: string) => void;
  readonly onStartAgain: () => Promise<void>;
}) {
  const [isOpen, setOpen] = useState(false);
  return (
    <>
      <Pressable
        accessibilityRole="button"
        accessibilityLabel="Demo, sample data. Show the sample codes"
        onPress={() => setOpen(true)}
        style={{
          minHeight: size.touch,
          paddingHorizontal: space.md,
          flexDirection: "row",
          alignItems: "center",
          justifyContent: "space-between",
          gap: space.sm,
          backgroundColor: color.brand,
        }}
      >
        <Words kind="strong" most={1.2}>
          DEMO. Sample data
        </Words>
        <Words kind="strong" most={1.2} style={{ textDecorationLine: "underline" }}>
          Codes
        </Words>
      </Pressable>
      <Modal visible={isOpen} onRequestClose={() => setOpen(false)} animationType="none">
        <SafeAreaView style={{ flex: 1, backgroundColor: color.page }}>
          <ScrollView contentContainerStyle={{ padding: space.md, gap: space.md }}>
            <Words kind="heading" isHeading>
              Demo codes
            </Words>
            <Notice tone="attention" icon="info" title="Nothing here is real">
              People, parcels and codes are made up. This app cannot reach any server.
            </Notice>
            <Card title="To sign in">
              <Facts
                rows={[
                  ["A rider", "Any other Kenyan mobile number"],
                  ["The shop", Object.values(SHOP_NUMBERS).join(" or ")],
                  ["Code", SIGN_IN_CODE],
                ]}
              />
            </Card>
            <Card title="For every parcel">
              <Facts
                rows={[
                  ["Last 4 digits", DIGITS],
                  ["Code", CODE],
                ]}
              />
              <Words>The seller, the buyer and the return all use the same code here.</Words>
            </Card>
            <Card title="A rider’s square">
              <Words>
                For the shop. With a second phone you can show a real one: sign in there as a rider
                and hand in at a shop.
              </Words>
              <Button
                kind="second"
                icon="scan"
                label="Show this square to the scanner"
                onPress={() => {
                  setOpen(false);
                  props.onShow(RIDERS_SQUARE);
                }}
              />
            </Card>
            {LABELS.map(({ trackingNumber, person }) => (
              <Card key={trackingNumber} title={inGroups(trackingNumber)}>
                <Words>{`From Njeri Fabrics to ${person}`}</Words>
                <Button
                  kind="second"
                  icon="scan"
                  label="Show this label to the scanner"
                  onPress={() => {
                    setOpen(false);
                    props.onShow(trackingNumber);
                  }}
                />
              </Card>
            ))}
            <Words>
              Open a page that scans first. A square code with the 13 digits works with the camera
              too, for example on another screen.
            </Words>
            <Words>
              {`Brian pays the seller at the door. After “The buyer says they have paid” the seller answers in about ${SELLER_ANSWERS_AFTER_MS / 1_000} seconds. Then look for the answer again.`}
            </Words>
            <Button
              kind="danger"
              label="Start the demo again"
              onPress={async () => {
                await props.onStartAgain();
                setOpen(false);
              }}
            />
          </ScrollView>
          <View style={{ padding: space.md }}>
            <Button label="Close" onPress={() => setOpen(false)} />
          </View>
        </SafeAreaView>
      </Modal>
    </>
  );
}
