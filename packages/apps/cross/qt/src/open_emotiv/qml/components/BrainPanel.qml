import QtQuick
import QtQuick.Layouts

ColumnLayout {
    spacing: 10

    RowLayout {
        Layout.fillWidth: true
        Text {
            text: "Python brain visualization"
            color: theme.text
            font.pixelSize: 14
            font.weight: Font.DemiBold
        }
        Item { Layout.fillWidth: true }
        Rectangle {
            width: 7
            height: 7
            radius: 4
            color: session.running ? theme.success : theme.textMuted
        }
    }

    // Frequency-band selector — the BrainViz-style spectral decomposition of
    // the 3D scalp view. Composite is the default engagement-ratio coloring.
    Row {
        spacing: 5
        Repeater {
            model: ["composite", "delta", "theta", "alpha", "beta", "gamma"]
            delegate: Rectangle {
                required property var modelData
                width: bandText.implicitWidth + 14
                height: 20
                radius: 10
                color: session.vizBand === modelData ? theme.accentSoft : "transparent"
                border.width: 1
                border.color: session.vizBand === modelData ? theme.accent : theme.line
                Text {
                    id: bandText
                    anchors.centerIn: parent
                    text: modelData === "composite" ? "all" : modelData
                    color: session.vizBand === modelData ? theme.accent : theme.textMuted
                    font.pixelSize: 10
                    font.weight: session.vizBand === modelData ? Font.DemiBold : Font.Normal
                }
                MouseArea {
                    anchors.fill: parent
                    cursorShape: Qt.PointingHandCursor
                    onClicked: session.setVizBand(modelData)
                }
            }
        }
    }

    Rectangle {
        Layout.fillWidth: true
        Layout.fillHeight: true
        Layout.preferredHeight: 180
        Layout.minimumHeight: 110
        radius: 10
        color: theme.figureBg
        border.width: 1
        border.color: theme.line
        clip: true

        Image {
            id: brainImage
            anchors.fill: parent
            source: "image://brain/live"
            fillMode: Image.PreserveAspectFit
            cache: false
            asynchronous: false
        }

        // Drag to rotate the 3D mesh — horizontal drag orbits azimuth,
        // vertical drag tilts elevation. Throttled to one render per gesture frame.
        MouseArea {
            anchors.fill: parent
            property real lastX: 0
            property real lastY: 0
            property int throttle: 0
            cursorShape: Qt.OpenHandCursor
            onPressed: function(mouse) {
                lastX = mouse.x
                lastY = mouse.y
                cursorShape = Qt.ClosedHandCursor
            }
            onReleased: cursorShape = Qt.OpenHandCursor
            onPositionChanged: function(mouse) {
                if (!pressed)
                    return
                throttle++
                if (throttle % 3 !== 0) {
                    lastX = mouse.x
                    lastY = mouse.y
                    return
                }
                session.rotateViz((mouse.x - lastX) * 0.9, (lastY - mouse.y) * 0.9)
                lastX = mouse.x
                lastY = mouse.y
            }
        }

        Text {
            anchors.right: parent.right
            anchors.bottom: parent.bottom
            anchors.margins: 8
            text: "drag to rotate"
            color: theme.textMuted
            font.pixelSize: 9
            opacity: 0.7
        }

        Connections {
            target: session
            function onBrainUpdated() {
                brainImage.source = ""
                brainImage.source = "image://brain/live?rev=" + session.brainVersion
            }
        }
    }

    Text {
        text: "Matplotlib-rendered scalp engagement and stylized cortical activation. Spatial mapping is illustrative rather than source localization."
        color: theme.textMuted
        font.pixelSize: 11
        wrapMode: Text.WordWrap
        Layout.fillWidth: true
    }
}
