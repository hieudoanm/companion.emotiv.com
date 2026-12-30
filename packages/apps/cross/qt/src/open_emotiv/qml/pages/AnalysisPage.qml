import QtQuick
import QtQuick.Layouts
import "../components"

RowLayout {
    spacing: 16

    Panel {
        Layout.fillWidth: true
        Layout.fillHeight: true

        ColumnLayout {
            anchors.fill: parent
            spacing: 10

            RowLayout {
                Layout.fillWidth: true
                Column {
                    Layout.fillWidth: true
                    Text { text: "Session review"; color: theme.text; font.pixelSize: 14; font.weight: Font.DemiBold }
                    Text {
                        text: session.reviewReady ? "Phase-shaded metric trajectories, band power, quality, and task events" : "Complete an experiment — the statistical review renders here"
                        color: theme.textMuted
                        font.pixelSize: 11
                        elide: Text.ElideRight
                    }
                }
                ActionButton {
                    Layout.preferredWidth: 86
                    text: "Export"
                    onClicked: session.exportSession()
                }
                ActionButton {
                    Layout.preferredWidth: 92
                    text: "Publish"
                    onClicked: session.publishLastExport()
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
                    id: reviewImage
                    anchors.fill: parent
                    fillMode: Image.PreserveAspectFit
                    cache: false
                    asynchronous: false
                    source: session.reviewReady ? "image://brain/review?rev=" + session.reviewVersion : ""
                    visible: session.reviewReady
                }
                Text {
                    anchors.centerIn: parent
                    visible: !session.reviewReady
                    text: "No completed session yet"
                    color: theme.textMuted
                    font.pixelSize: 13
                }
                Connections {
                    target: session
                    function onReviewUpdated() {
                        if (session.reviewReady) {
                            reviewImage.source = ""
                            reviewImage.source = "image://brain/review?rev=" + session.reviewVersion + "-" + Date.now()
                        }
                    }
                }
            }
        }
    }

    Panel {
        Layout.preferredWidth: 420
        Layout.fillHeight: true

        ColumnLayout {
            anchors.fill: parent
            spacing: 10

            Column {
                Layout.fillWidth: true
                Text { text: "Phase statistics"; color: theme.text; font.pixelSize: 14; font.weight: Font.DemiBold }
                Text { text: "Mean metric per phase · Δ attention vs baseline · Cohen's d"; color: theme.textMuted; font.pixelSize: 11 }
            }

            RowLayout {
                Layout.fillWidth: true
                spacing: 6
                Text { text: "Phase"; color: theme.textMuted; font.pixelSize: 10; Layout.preferredWidth: 86 }
                Text { text: "Attn"; color: theme.textMuted; font.pixelSize: 10; Layout.preferredWidth: 38; horizontalAlignment: Text.AlignRight }
                Text { text: "Flow"; color: theme.textMuted; font.pixelSize: 10; Layout.preferredWidth: 38; horizontalAlignment: Text.AlignRight }
                Text { text: "Δ"; color: theme.textMuted; font.pixelSize: 10; Layout.preferredWidth: 40; horizontalAlignment: Text.AlignRight }
                Text { text: "d"; color: theme.textMuted; font.pixelSize: 10; Layout.preferredWidth: 40; horizontalAlignment: Text.AlignRight }
                Text { text: "Qual"; color: theme.textMuted; font.pixelSize: 10; Layout.preferredWidth: 38; horizontalAlignment: Text.AlignRight }
                Text { text: "Hits"; color: theme.textMuted; font.pixelSize: 10; Layout.fillWidth: true; horizontalAlignment: Text.AlignRight }
            }
            Rectangle { Layout.fillWidth: true; height: 1; color: theme.line }

            Repeater {
                model: session.reviewModel
                delegate: RowLayout {
                    required property var modelData
                    Layout.fillWidth: true
                    spacing: 6
                    Text { text: modelData.phase; color: theme.text; font.pixelSize: 11; Layout.preferredWidth: 86; elide: Text.ElideRight }
                    Text { text: modelData.attention.toFixed(0); color: theme.cyan; font.pixelSize: 11; Layout.preferredWidth: 38; horizontalAlignment: Text.AlignRight }
                    Text { text: modelData.flow.toFixed(0); color: theme.violet; font.pixelSize: 11; Layout.preferredWidth: 38; horizontalAlignment: Text.AlignRight }
                    Text { text: (modelData.change > 0 ? "+" : "") + modelData.change.toFixed(1); color: modelData.change >= 0 ? theme.success : theme.error; font.pixelSize: 11; Layout.preferredWidth: 40; horizontalAlignment: Text.AlignRight }
                    Text { text: modelData.effect.toFixed(2); color: theme.textSecondary; font.pixelSize: 11; Layout.preferredWidth: 40; horizontalAlignment: Text.AlignRight }
                    Text { text: modelData.quality.toFixed(0) + "%"; color: theme.textSecondary; font.pixelSize: 11; Layout.preferredWidth: 38; horizontalAlignment: Text.AlignRight }
                    Text { text: modelData.hits + "/" + (modelData.hits + modelData.misses) + " · " + modelData.rt.toFixed(0) + "ms"; color: theme.textMuted; font.pixelSize: 10; Layout.fillWidth: true; horizontalAlignment: Text.AlignRight; elide: Text.ElideRight }
                }
            }

            Text {
                visible: session.reviewModel.length === 0
                text: "No statistical data yet"
                color: theme.textMuted
                font.pixelSize: 11
            }

            Rectangle { Layout.fillWidth: true; height: 1; color: theme.line; visible: session.reviewInsights.length > 0 }

            Column {
                Layout.fillWidth: true
                spacing: 4
                visible: session.insightModel.length > 0
                Text { text: "Local performance heuristics"; color: theme.text; font.pixelSize: 12; font.weight: Font.DemiBold }
                Repeater {
                    model: session.insightModel
                    delegate: RowLayout {
                        required property var modelData
                        Layout.fillWidth: true
                        Text { text: modelData.label; color: theme.textSecondary; font.pixelSize: 10; Layout.fillWidth: true }
                        Text { text: modelData.value.toFixed(0) + "/100"; color: theme.text; font.pixelSize: 10; font.weight: Font.Medium }
                    }
                }
                Repeater {
                    model: session.insightSummary
                    delegate: Text {
                        required property var modelData
                        width: parent.width
                        text: "• " + modelData
                        color: theme.textMuted
                        font.pixelSize: 9
                        wrapMode: Text.WordWrap
                    }
                }
            }

            Column {
                Layout.fillWidth: true
                spacing: 4
                Text { text: "Statistical insights"; color: theme.text; font.pixelSize: 12; font.weight: Font.DemiBold }
                Repeater {
                    model: session.reviewInsights
                    delegate: Text {
                        required property var modelData
                        width: parent.width
                        text: "• " + modelData
                        color: theme.textSecondary
                        font.pixelSize: 10
                        wrapMode: Text.WordWrap
                    }
                }
            }

            Item { Layout.fillHeight: true }

            Text {
                width: parent.width
                Layout.fillWidth: true
                text: "Heuristics and effect sizes are descriptive single-session statistics — not clinical or vendor-validated measurements. Export includes CSV, BIDS-like TSV, EDF, NPZ, and JSON."
                color: theme.textMuted
                font.pixelSize: 9
                wrapMode: Text.WordWrap
            }
        }
    }
}
