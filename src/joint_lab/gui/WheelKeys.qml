import QtQuick 2.9

Rectangle {
  id: hint
  property bool focused: false
  property int intent: 0
  width: 358
  height: 36
  radius: 5
  color: "#ed152834"
  Text {
    anchors.centerIn: parent
    visible: !hint.focused
    text: "Click the 3D view to drive with W / S or the arrows"
    color: "#ffffff"
    font.pixelSize: 13
  }
  Row {
    anchors.centerIn: parent
    visible: hint.focused
    spacing: 15
    Repeater {
      model: ["W ↑  Forward", "S ↓  Reverse", "A / D  Turn", "Space  Stop"]
      Text {
        text: modelData
        color: (hint.intent & [1, 2, 12, 16][index]) ? "#62f4ca" : "#ffffff"
        font.pixelSize: 13
        font.weight: Font.DemiBold
      }
    }
  }
}
