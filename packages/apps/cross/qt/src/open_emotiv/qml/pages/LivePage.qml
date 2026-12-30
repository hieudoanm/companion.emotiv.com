import QtQuick
import QtQuick.Layouts
import "../components"

ColumnLayout {
    spacing: 16

    function formatTime(totalSeconds) {
        var s = Math.floor(totalSeconds)
        var m = Math.floor(s / 60)
        var r = s % 60
        return (m < 10 ? "0" + m : m) + ":" + (r < 10 ? "0" + r : r)
    }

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
            masked: session.feedbackMasked
            value: session.attention
            detail: session.baselineReady ? "Δ " + session.attentionDelta + "% vs baseline" : "Baseline calibration in progress"
            meterColor: theme.cyan
        }
        MetricCard {
            Layout.fillWidth: true
            Layout.fillHeight: true
            label: "Flow"
            masked: session.feedbackMasked
            value: session.flow
            detail: "Relaxed focused-state composite"
            meterColor: theme.violet
        }
        MetricCard {
            Layout.fillWidth: true
            Layout.fillHeight: true
            label: "Cognitive load"
            masked: session.feedbackMasked
            value: session.cognitiveLoad
            detail: "Theta and gamma burden estimate"
            meterColor: theme.warning
        }
        MetricCard {
            Layout.fillWidth: true
            Layout.fillHeight: true
            label: "Relaxation"
            masked: session.feedbackMasked
            value: session.relaxation
            detail: "Alpha dominance across the scalp"
            meterColor: theme.success
        }
    }

    // Closed-loop feedback reward bar — the contingent signal the participant uses.
    Rectangle {
        Layout.fillWidth: true
        Layout.preferredHeight: 44
        radius: 11
        color: theme.surface
        border.width: 1
        border.color: session.feedbackGated ? theme.warning : theme.border
        visible: session.feedbackVisible

        RowLayout {
            anchors.fill: parent
            anchors.leftMargin: 15
            anchors.rightMargin: 15
            spacing: 14

            Text {
                text: session.feedbackGated ? "Feedback paused — artifact" : "Feedback reward"
                color: session.feedbackGated ? theme.warning : theme.textSecondary
                font.pixelSize: 12
                font.weight: Font.Medium
                Layout.preferredWidth: 160
                elide: Text.ElideRight
            }
            Item {
                Layout.fillWidth: true
                Layout.preferredHeight: 14
                Rectangle {
                    anchors.fill: parent
                    radius: 7
                    color: theme.line
                }
                Rectangle {
                    width: parent.width * session.reward
                    height: parent.height
                    radius: 7
                    color: session.feedbackGated ? theme.textMuted : theme.cyan
                    Behavior on width { NumberAnimation { duration: 160; easing.type: Easing.OutCubic } }
                }
                Rectangle {
                    x: parent.width * session.feedbackThreshold - 1
                    width: 2
                    height: parent.height + 6
                    anchors.verticalCenter: parent.verticalCenter
                    color: theme.textSecondary
                }
            }
            Text {
                text: Math.round(session.reward * 100) + "%"
                color: theme.text
                font.pixelSize: 14
                font.weight: Font.DemiBold
                Layout.preferredWidth: 44
                horizontalAlignment: Text.AlignRight
            }
        }
    }

    // Literature-derived indices — citable spectral ratios with their sources,
    // the transparent local answer to EmotivIQ's proprietary cloud metrics.
    Rectangle {
        Layout.fillWidth: true
        Layout.preferredHeight: 52
        radius: 11
        color: theme.surface
        border.width: 1
        border.color: theme.border

        RowLayout {
            anchors.fill: parent
            anchors.leftMargin: 15
            anchors.rightMargin: 15
            spacing: 10

            Text {
                text: "Literature\nindices"
                color: theme.textMuted
                font.pixelSize: 9
                lineHeight: 1.1
                Layout.preferredWidth: 46
            }

            Repeater {
                model: session.indexModel
                delegate: Column {
                    required property var modelData
                    Layout.fillWidth: true
                    Layout.preferredWidth: 1
                    spacing: 1
                    Row {
                        spacing: 5
                        Text {
                            text: modelData.label
                            color: theme.textSecondary
                            font.pixelSize: 10
                            font.weight: Font.Medium
                        }
                        Text {
                            text: Math.round(modelData.value)
                            color: modelData.value >= 66 ? theme.cyan : modelData.value >= 33 ? theme.text : theme.textMuted
                            font.pixelSize: 12
                            font.weight: Font.DemiBold
                        }
                    }
                    Rectangle {
                        width: parent.width
                        height: 3
                        radius: 2
                        color: theme.line
                        Rectangle {
                            width: parent.width * Math.min(100, Math.max(0, modelData.value)) / 100
                            height: parent.height
                            radius: 2
                            color: theme.accent
                        }
                    }
                    Text {
                        text: modelData.method
                        color: theme.textMuted
                        font.pixelSize: 7
                        elide: Text.ElideRight
                        width: parent.width
                    }
                }
            }
        }
    }

    // Manual event markers — the EmotivPRO-style "annotate while recording" workflow.
    Rectangle {
        Layout.fillWidth: true
        Layout.preferredHeight: 40
        radius: 10
        color: theme.surface
        border.width: 1
        border.color: theme.border
        visible: session.running

        RowLayout {
            anchors.fill: parent
            anchors.leftMargin: 10
            anchors.rightMargin: 10
            spacing: 10

            Text {
                text: "Marker"
                color: theme.textSecondary
                font.pixelSize: 11
                font.weight: Font.Medium
            }
            Rectangle {
                Layout.fillWidth: true
                Layout.preferredHeight: 26
                radius: 7
                color: theme.surfaceAlt
                border.width: 1
                border.color: markerInput.activeFocus ? theme.accent : theme.line
                TextInput {
                    id: markerInput
                    anchors.fill: parent
                    anchors.leftMargin: 8
                    anchors.rightMargin: 8
                    verticalAlignment: TextInput.AlignVCenter
                    color: theme.text
                    font.pixelSize: 11
                    clip: true
                    Keys.onReturnPressed: markerButton.clicked()
                    Keys.onEnterPressed: markerButton.clicked()
                    Text {
                        anchors.verticalCenter: parent.verticalCenter
                        visible: !markerInput.text
                        text: "Label the moment — eyes closed, artifact, event…"
                        color: theme.textMuted
                        font.pixelSize: 11
                    }
                }
            }
            ActionButton {
                id: markerButton
                Layout.preferredWidth: 106
                text: "Drop marker"
                onClicked: {
                    var label = markerInput.text.trim()
                    session.addMarker(label.length ? label : "manual marker")
                    markerInput.text = ""
                }
            }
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
                            text: session.phaseTitle + " · " + session.phaseInstruction
                            color: theme.textMuted
                            font.pixelSize: 11
                        }
                    }
                    Rectangle {
                        visible: session.taskActive
                        Layout.preferredWidth: 128
                        Layout.preferredHeight: 40
                        radius: 9
                        color: theme.surfaceAlt
                        border.width: 1
                        border.color: theme.accent
                        RowLayout {
                            anchors.fill: parent
                            anchors.leftMargin: 10
                            anchors.rightMargin: 10
                            spacing: 8
                            Text {
                                text: session.taskSymbol
                                color: theme.cyan
                                font.pixelSize: 22
                                font.weight: Font.Bold
                                Layout.preferredWidth: 22
                            }
                            Column {
                                Layout.fillWidth: true
                                spacing: 1
                                Text {
                                    text: "Press SPACE on target"
                                    color: theme.textSecondary
                                    font.pixelSize: 10
                                    font.weight: Font.Medium
                                    elide: Text.ElideRight
                                }
                                Text {
                                    text: session.taskSummary
                                    color: theme.textMuted
                                    font.pixelSize: 9
                                    elide: Text.ElideRight
                                }
                            }
                        }
                        MouseArea {
                            anchors.fill: parent
                            cursorShape: Qt.PointingHandCursor
                            onClicked: session.respondTarget()
                        }
                    }
                    Column {
                        spacing: 2
                        Text {
                            text: Math.round(session.signalQuality) + "% quality"
                            color: session.signalQuality > 70 ? theme.cyan : theme.warning
                            font.pixelSize: 11
                            font.weight: Font.Medium
                            horizontalAlignment: Text.AlignRight
                        }
                        Text {
                            text: session.artifactFlags
                            color: session.artifactActive ? theme.warning : theme.textMuted
                            font.pixelSize: 9
                            horizontalAlignment: Text.AlignRight
                        }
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
            ColumnLayout {
                anchors.fill: parent
                spacing: 14
                BrainPanel {
                    Layout.fillWidth: true
                    Layout.fillHeight: true
                }
                SpectrogramPanel {
                    Layout.fillWidth: true
                }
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

            // Media stimulus presentation surface — time-locked exposure in view
            // while the EEG keeps recording underneath.
            Rectangle {
                visible: session.stimulusActive
                anchors.centerIn: parent
                width: Math.min(parent.width - 80, 560)
                height: Math.min(parent.height - 80, 340)
                radius: 12
                color: theme.surface
                border.width: 1
                border.color: theme.accent
                z: 20
                opacity: visible ? 1.0 : 0.0
                Behavior on opacity { NumberAnimation { duration: 160 } }
                ColumnLayout {
                    anchors.fill: parent
                    anchors.margins: 18
                    spacing: 10
                    Text {
                        text: session.stimulusLabel + (session.stimulusSummary.length ? " · " + session.stimulusSummary : "")
                        color: theme.textMuted
                        font.pixelSize: 11
                        font.weight: Font.Medium
                        Layout.fillWidth: true
                        elide: Text.ElideRight
                    }
                    Item {
                        Layout.fillWidth: true
                        Layout.fillHeight: true
                        Text {
                            visible: session.stimulusKind === "text"
                            anchors.centerIn: parent
                            width: parent.width - 24
                            text: session.stimulusContent
                            color: theme.text
                            font.pixelSize: 26
                            font.weight: Font.DemiBold
                            horizontalAlignment: Text.AlignHCenter
                            wrapMode: Text.WordWrap
                        }
                        Image {
                            visible: session.stimulusKind === "image"
                            anchors.centerIn: parent
                            width: Math.min(parent.width - 24, implicitWidth)
                            height: parent.height - 24
                            fillMode: Image.PreserveAspectFit
                            source: session.stimulusKind === "image" && session.stimulusContent.length
                                ? (session.stimulusContent.indexOf("://") >= 0 ? session.stimulusContent : "file://" + session.stimulusContent)
                                : ""
                            asynchronous: true
                        }
                        Rectangle {
                            visible: session.stimulusKind === "blank"
                            anchors.fill: parent
                            color: "transparent"
                        }
                    }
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
                    Text { text: formatTime(session.phaseRemaining) + " remaining · " + session.phaseTitle; color: theme.textMuted; font.pixelSize: 11; elide: Text.ElideRight }
                }
                Repeater {
                    model: session.phaseModel
                    delegate: RowLayout {
                        required property var modelData
                        Layout.fillWidth: true
                        Layout.preferredHeight: 19
                        spacing: 8
                        Rectangle {
                            width: 6
                            height: 6
                            radius: 3
                            color: modelData.status === "complete" ? theme.success : modelData.status === "active" ? theme.cyan : theme.textMuted
                            Layout.alignment: Qt.AlignVCenter
                        }
                        Text {
                            text: modelData.n
                            color: theme.accent
                            font.pixelSize: 10
                            font.weight: Font.Bold
                            Layout.preferredWidth: 20
                        }
                        Text {
                            text: modelData.title + (modelData.task && modelData.task !== "none" ? " · " + modelData.task : "")
                            color: modelData.status === "active" ? theme.cyan : theme.text
                            font.pixelSize: 11
                            font.weight: Font.Medium
                            Layout.fillWidth: true
                            elide: Text.ElideRight
                        }
                        Rectangle {
                            Layout.preferredWidth: 46
                            Layout.preferredHeight: 4
                            radius: 2
                            color: theme.line
                            Rectangle {
                                width: parent.width * modelData.progress
                                height: parent.height
                                radius: parent.radius
                                color: modelData.status === "complete" ? theme.success : theme.cyan
                            }
                        }
                    }
                }
            }
        }
    }
}
