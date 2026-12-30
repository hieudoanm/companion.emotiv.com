import QtQuick
import QtQuick.Layouts

ColumnLayout {
    spacing: 10

    RowLayout {
        Layout.fillWidth: true
        Text {
            text: "Time-frequency spectrogram"
            color: theme.text
            font.pixelSize: 14
            font.weight: Font.DemiBold
        }
        Item { Layout.fillWidth: true }
        Text {
            text: "frontal vs posterior · 0–45 Hz · trailing 30 s"
            color: theme.textMuted
            font.pixelSize: 11
        }
    }

    Rectangle {
        Layout.fillWidth: true
        Layout.preferredHeight: 150
        Layout.minimumHeight: 110
        radius: 10
        color: theme.figureBg
        border.width: 1
        border.color: theme.line
        clip: true

        Image {
            id: spectrogramImage
            anchors.fill: parent
            anchors.margins: 2
            source: "image://brain/spectrogram"
            fillMode: Image.PreserveAspectFit
            cache: false
            asynchronous: false
        }

        Connections {
            target: session
            function onBrainUpdated() {
                spectrogramImage.source = ""
                spectrogramImage.source = "image://brain/spectrogram?rev=" + session.spectrogramVersion
            }
        }
    }

    Text {
        text: "Sliding STFT power in dB. Alpha modulation appears as a bright horizontal band near 10 Hz; broadband muscle contamination floods the upper frequencies."
        color: theme.textMuted
        font.pixelSize: 11
        wrapMode: Text.WordWrap
        Layout.fillWidth: true
    }
}
