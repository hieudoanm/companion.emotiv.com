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

    Rectangle {
        Layout.fillWidth: true
        Layout.fillHeight: true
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
