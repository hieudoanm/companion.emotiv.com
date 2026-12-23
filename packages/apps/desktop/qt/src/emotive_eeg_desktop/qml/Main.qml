import QtQuick
import QtQuick.Layouts
import QtQuick.Controls
import "components"

ApplicationWindow {
    id: win
    width: 1440
    height: 920
    minimumWidth: 1120
    minimumHeight: 760
    visible: true
    title: "Emotive EEG — Attention & Flow Neurofeedback"
    color: theme.bg

    function formatTime(totalSeconds) {
        var s = Math.floor(totalSeconds)
        var m = Math.floor(s / 60)
        var r = s % 60
        return (m < 10 ? "0" + m : m) + ":" + (r < 10 ? "0" + r : r)
    }

    RowLayout {
        anchors.fill: parent
        spacing: 0

        Sidebar {}

        ColumnLayout {
            Layout.fillWidth: true
            Layout.fillHeight: true
            spacing: 0

            Rectangle {
                Layout.fillWidth: true
                Layout.preferredHeight: 72
                color: theme.bg
                border.width: 0

                Rectangle {
                    anchors.left: parent.left
                    anchors.right: parent.right
                    anchors.bottom: parent.bottom
                    height: 1
                    color: theme.line
                }

                RowLayout {
                    anchors.fill: parent
                    anchors.leftMargin: 24
                    anchors.rightMargin: 24
                    spacing: 14

                    Column {
                        Layout.fillWidth: true
                        spacing: 2
                        Text {
                            text: "Attention and flow regulation"
                            color: theme.text
                            font.pixelSize: 17
                            font.weight: Font.DemiBold
                        }
                        Text {
                            text: session.status
                            color: theme.textMuted
                            font.pixelSize: 12
                            elide: Text.ElideRight
                        }
                    }

                    Rectangle {
                        Layout.preferredWidth: 108
                        Layout.preferredHeight: 34
                        radius: 17
                        color: session.running ? "#123423" : theme.surfaceAlt
                        border.width: 1
                        border.color: session.running ? "#22543A" : theme.border
                        Row {
                            anchors.centerIn: parent
                            spacing: 7
                            Rectangle {
                                width: 7
                                height: 7
                                radius: 4
                                color: session.running ? theme.success : theme.textMuted
                                anchors.verticalCenter: parent.verticalCenter
                            }
                            Text {
                                text: session.running ? "Streaming" : "Paused"
                                color: session.running ? "#B7F7CF" : theme.textSecondary
                                font.pixelSize: 12
                                font.weight: Font.Medium
                            }
                        }
                    }

                    Text {
                        text: win.formatTime(session.elapsed)
                        color: theme.text
                        font.pixelSize: 18
                        font.weight: Font.DemiBold
                    }

                    ActionButton {
                        Layout.preferredWidth: 106
                        primary: !session.running
                        text: session.running ? "Pause" : "Start demo"
                        onClicked: session.running ? session.stop() : session.startDemo()
                    }
                    ActionButton {
                        Layout.preferredWidth: 80
                        text: "Reset"
                        onClicked: session.reset()
                    }
                    ActionButton {
                        Layout.preferredWidth: 86
                        text: "Export"
                        onClicked: session.exportSession()
                    }
                }
            }

            ColumnLayout {
                Layout.fillWidth: true
                Layout.fillHeight: true
                Layout.margins: 20
                spacing: 16

                RowLayout {
                    Layout.fillWidth: true
                    Layout.preferredHeight: 92
                    Layout.maximumHeight: 92
                    Layout.minimumHeight: 92
                    spacing: 14

                    MetricCard {
                        Layout.fillWidth: true
                        Layout.fillHeight: true
                        label: "Attention"
                        value: session.attention
                        detail: "Frontal beta relative to alpha + theta"
                        meterColor: theme.cyan
                    }
                    MetricCard {
                        Layout.fillWidth: true
                        Layout.fillHeight: true
                        label: "Flow"
                        value: session.flow
                        detail: "Relaxed focused-state composite"
                        meterColor: theme.violet
                    }
                    MetricCard {
                        Layout.fillWidth: true
                        Layout.fillHeight: true
                        label: "Cognitive load"
                        value: session.cognitiveLoad
                        detail: "Theta and gamma burden estimate"
                        meterColor: theme.warning
                    }
                    MetricCard {
                        Layout.fillWidth: true
                        Layout.fillHeight: true
                        label: "Relaxation"
                        value: session.relaxation
                        detail: "Alpha dominance across the scalp"
                        meterColor: theme.success
                    }
                }

                RowLayout {
                    Layout.fillWidth: true
                    Layout.fillHeight: true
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
                                    Text {
                                        text: "Live EEG"
                                        color: theme.text
                                        font.pixelSize: 14
                                        font.weight: Font.DemiBold
                                    }
                                    Text {
                                        text: "14 channels · normalized amplitude · 1.25 s visible window"
                                        color: theme.textMuted
                                        font.pixelSize: 11
                                    }
                                }
                                Text {
                                    text: "128 Hz"
                                    color: theme.cyan
                                    font.pixelSize: 11
                                    font.weight: Font.Medium
                                }
                            }

                            EegCanvas {
                                Layout.fillWidth: true
                                Layout.fillHeight: true
                                series: session.channelSeries
                            }
                        }
                    }

                    Panel {
                        Layout.preferredWidth: 405
                        Layout.fillHeight: true
                        padding: 15
                        BrainPanel {
                            anchors.fill: parent
                        }
                    }
                }

                RowLayout {
                    Layout.fillWidth: true
                    Layout.preferredHeight: 190
                    Layout.maximumHeight: 190
                    Layout.minimumHeight: 190
                    spacing: 16

                    Panel {
                        Layout.preferredWidth: 315
                        Layout.fillHeight: true
                        ColumnLayout {
                            anchors.fill: parent
                            spacing: 12
                            Column {
                                Layout.fillWidth: true
                                Text { text: "Band power"; color: theme.text; font.pixelSize: 14; font.weight: Font.DemiBold }
                                Text { text: "Relative spectral distribution"; color: theme.textMuted; font.pixelSize: 11 }
                            }
                            BandBars {
                                Layout.fillWidth: true
                                bands: session.bandPower
                            }
                        }
                    }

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
                                    Text { text: "Session trajectory"; color: theme.text; font.pixelSize: 14; font.weight: Font.DemiBold }
                                    Text { text: "Attention and flow over the last three minutes"; color: theme.textMuted; font.pixelSize: 11 }
                                }
                                Row {
                                    spacing: 14
                                    Row {
                                        spacing: 6
                                        Rectangle { width: 8; height: 8; radius: 4; color: theme.cyan; anchors.verticalCenter: parent.verticalCenter }
                                        Text { text: "Attention"; color: theme.textMuted; font.pixelSize: 11; anchors.verticalCenter: parent.verticalCenter }
                                    }
                                    Row {
                                        spacing: 6
                                        Rectangle { width: 8; height: 8; radius: 4; color: theme.violet; anchors.verticalCenter: parent.verticalCenter }
                                        Text { text: "Flow"; color: theme.textMuted; font.pixelSize: 11; anchors.verticalCenter: parent.verticalCenter }
                                    }
                                }
                            }
                            LineChart {
                                Layout.fillWidth: true
                                Layout.fillHeight: true
                                attentionData: session.attentionHistory
                                flowData: session.flowHistory
                            }
                        }
                    }

                    Panel {
                        Layout.preferredWidth: 320
                        Layout.fillHeight: true
                        ColumnLayout {
                            anchors.fill: parent
                            spacing: 9
                            Column {
                                Layout.fillWidth: true
                                Text { text: "Study protocol"; color: theme.text; font.pixelSize: 14; font.weight: Font.DemiBold }
                                Text { text: "Pilot feasibility design"; color: theme.textMuted; font.pixelSize: 11 }
                            }
                            Repeater {
                                model: [
                                    { n: "01", t: "Baseline", d: "2 min eyes-open resting EEG" },
                                    { n: "02", t: "Calibration", d: "Person-specific attention bands" },
                                    { n: "03", t: "Feedback", d: "Adaptive visual attention training" },
                                    { n: "04", t: "Transfer", d: "No-feedback sustained-attention task" }
                                ]
                                delegate: RowLayout {
                                    required property var modelData
                                    Layout.fillWidth: true
                                    spacing: 10
                                    Text {
                                        text: modelData.n
                                        color: theme.accent
                                        font.pixelSize: 11
                                        font.weight: Font.Bold
                                        Layout.preferredWidth: 24
                                    }
                                    Column {
                                        Layout.fillWidth: true
                                        Text { text: modelData.t; color: theme.text; font.pixelSize: 12; font.weight: Font.Medium }
                                        Text { text: modelData.d; color: theme.textMuted; font.pixelSize: 11; elide: Text.ElideRight }
                                    }
                                }
                            }
                        }
                    }
                }
            }

            Rectangle {
                Layout.fillWidth: true
                Layout.preferredHeight: 30
                color: theme.sidebarBg
                RowLayout {
                    anchors.fill: parent
                    anchors.leftMargin: 20
                    anchors.rightMargin: 20
                    Text {
                        text: "Research prototype — metrics are experimental and require validation"
                        color: theme.textMuted
                        font.pixelSize: 11
                    }
                    Item { Layout.fillWidth: true }
                    Text {
                        text: "Synthetic source · Emotiv-ready architecture"
                        color: theme.textSecondary
                        font.pixelSize: 11
                    }
                }
            }
        }
    }
}
