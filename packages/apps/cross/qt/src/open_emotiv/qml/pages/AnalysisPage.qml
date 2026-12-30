import QtQuick
import QtQuick.Layouts
import "../components"

RowLayout {
    spacing: 16

    Panel {
        Layout.fillWidth: true
        Layout.fillHeight: true

        Flickable {
            anchors.fill: parent
            contentWidth: width
            contentHeight: analysisCol.implicitHeight
            clip: true
            boundsBehavior: Flickable.StopAtBounds

        ColumnLayout {
            id: analysisCol
            width: parent.width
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
                Layout.preferredHeight: width * 0.58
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
                        if (session.erpReady) {
                            erpImage.source = ""
                            erpImage.source = "image://brain/erp?rev=" + session.erpVersion + "-" + Date.now()
                        }
                        if (session.comparisonModel.length > 0) {
                            compareImage.source = ""
                            compareImage.source = "image://brain/compare?rev=" + session.responsesVersion + "-" + Date.now()
                        }
                        if (session.spectralReady) {
                            psdImage.source = ""
                            psdImage.source = "image://brain/psd?rev=" + session.spectralVersion + "-" + Date.now()
                            coherenceImage.source = ""
                            coherenceImage.source = "image://brain/coherence?rev=" + session.spectralVersion + "-" + Date.now()
                        }
                        if (session.longitudinalReady) {
                            longitudinalImage.source = ""
                            longitudinalImage.source = "image://brain/longitudinal?rev=" + session.longitudinalSessions + "-" + Date.now()
                        }
                    }
                }
            }

            Rectangle {
                Layout.fillWidth: true
                Layout.preferredHeight: width * 0.56
                radius: 10
                color: theme.figureBg
                border.width: 1
                border.color: theme.line
                clip: true
                visible: session.erpReady

                Image {
                    id: erpImage
                    anchors.fill: parent
                    fillMode: Image.PreserveAspectFit
                    cache: false
                    asynchronous: false
                    source: session.erpReady ? "image://brain/erp?rev=" + session.erpVersion : ""
                }
            }

            Rectangle {
                Layout.fillWidth: true
                Layout.preferredHeight: width * 0.5
                radius: 10
                color: theme.figureBg
                border.width: 1
                border.color: theme.line
                clip: true
                visible: session.comparisonModel.length > 0

                Image {
                    id: compareImage
                    anchors.fill: parent
                    fillMode: Image.PreserveAspectFit
                    cache: false
                    asynchronous: false
                    source: session.comparisonModel.length > 0 ? "image://brain/compare?rev=" + session.responsesVersion : ""
                }
                Text {
                    anchors.left: parent.left
                    anchors.top: parent.top
                    anchors.margins: 10
                    text: "Variant comparison — mean response ± spread, effect vs control"
                    color: theme.textMuted
                    font.pixelSize: 10
                }
            }

            Rectangle {
                Layout.fillWidth: true
                Layout.preferredHeight: width * 0.52
                radius: 10
                color: theme.figureBg
                border.width: 1
                border.color: theme.line
                clip: true
                visible: session.spectralReady

                Image {
                    id: psdImage
                    anchors.fill: parent
                    fillMode: Image.PreserveAspectFit
                    cache: false
                    asynchronous: false
                    source: session.spectralReady ? "image://brain/psd?rev=" + session.spectralVersion : ""
                }
                Text {
                    anchors.left: parent.left
                    anchors.top: parent.top
                    anchors.margins: 10
                    text: "Spectral explorer — Welch power density per channel"
                    color: theme.textMuted
                    font.pixelSize: 10
                }
            }

            Rectangle {
                Layout.fillWidth: true
                Layout.preferredHeight: width * 0.52
                radius: 10
                color: theme.figureBg
                border.width: 1
                border.color: theme.line
                clip: true
                visible: session.spectralReady

                Image {
                    id: coherenceImage
                    anchors.fill: parent
                    fillMode: Image.PreserveAspectFit
                    cache: false
                    asynchronous: false
                    source: session.spectralReady ? "image://brain/coherence?rev=" + session.spectralVersion : ""
                }
                Text {
                    anchors.left: parent.left
                    anchors.top: parent.top
                    anchors.margins: 10
                    text: "Alpha coherence — power-weighted linear synchronization"
                    color: theme.textMuted
                    font.pixelSize: 10
                }
            }

            Rectangle {
                Layout.fillWidth: true
                Layout.preferredHeight: width * 0.52
                radius: 10
                color: theme.figureBg
                border.width: 1
                border.color: theme.line
                clip: true
                visible: session.longitudinalReady

                Image {
                    id: longitudinalImage
                    anchors.fill: parent
                    fillMode: Image.PreserveAspectFit
                    cache: false
                    asynchronous: false
                    source: session.longitudinalReady ? "image://brain/longitudinal?rev=" + session.longitudinalSessions : ""
                }
                Text {
                    anchors.left: parent.left
                    anchors.top: parent.top
                    anchors.margins: 10
                    text: "Longitudinal trajectories — session-over-session learning"
                    color: theme.textMuted
                    font.pixelSize: 10
                }
            }

            Rectangle {
                Layout.fillWidth: true
                Layout.preferredHeight: longitudinalTrends.implicitHeight + 24
                radius: 10
                color: theme.surfaceAlt
                border.width: 1
                border.color: theme.border
                visible: session.longitudinalModel.length > 0

                Column {
                    id: longitudinalTrends
                    anchors.left: parent.left
                    anchors.right: parent.right
                    anchors.top: parent.top
                    anchors.margins: 12
                    spacing: 5
                    Text {
                        text: "Trends across " + session.longitudinalSessions + " sessions — slope per session"
                        color: theme.text
                        font.pixelSize: 11
                        font.weight: Font.DemiBold
                    }
                    Repeater {
                        model: session.longitudinalModel
                        delegate: RowLayout {
                            required property var modelData
                            width: parent.width
                            Text { text: modelData.metric; color: theme.textMuted; font.pixelSize: 10; Layout.preferredWidth: 110 }
                            Text {
                                text: (modelData.slope > 0 ? "+" : "") + modelData.slope + " /session " + modelData.direction
                                color: modelData.meaningful ? (modelData.direction === "rising" ? theme.success : modelData.direction === "falling" ? theme.warning : theme.textMuted) : theme.textMuted
                                font.pixelSize: 10
                                Layout.fillWidth: true
                            }
                            Text { text: "r² " + modelData.r2; color: theme.textMuted; font.pixelSize: 9 }
                        }
                    }
                    Text {
                        visible: session.cohortModel.length > 0
                        text: "Cohort — mean slopes across participants"
                        color: theme.text
                        font.pixelSize: 11
                        font.weight: Font.DemiBold
                        topPadding: 6
                    }
                    Repeater {
                        model: session.cohortModel
                        delegate: RowLayout {
                            required property var modelData
                            width: parent.width
                            visible: session.cohortModel.length > 0
                            Text { text: modelData.metric; color: theme.textMuted; font.pixelSize: 10; Layout.preferredWidth: 110 }
                            Text {
                                text: (modelData.slope_mean > 0 ? "+" : "") + modelData.slope_mean + " mean · " + modelData.rising + "↑ " + modelData.falling + "↓ of " + modelData.participants
                                color: theme.textMuted
                                font.pixelSize: 10
                                Layout.fillWidth: true
                            }
                        }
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

            Column {
                Layout.fillWidth: true
                spacing: 4
                visible: session.erpModel.length > 0
                Text { text: "Event-related potentials"; color: theme.text; font.pixelSize: 12; font.weight: Font.DemiBold }
                Text { text: "Baseline-corrected epochs · type · window · peak channel · amplitude · latency"; color: theme.textMuted; font.pixelSize: 9 }
                Repeater {
                    model: session.erpModel
                    delegate: RowLayout {
                        required property var modelData
                        Layout.fillWidth: true
                        spacing: 6
                        Text { text: modelData.event_type; color: theme.text; font.pixelSize: 10; Layout.preferredWidth: 118; elide: Text.ElideRight }
                        Text { text: modelData.window; color: theme.cyan; font.pixelSize: 10; Layout.preferredWidth: 40 }
                        Text { text: modelData.peak_channel; color: theme.textSecondary; font.pixelSize: 10; Layout.preferredWidth: 34 }
                        Text { text: modelData.peak_amplitude_uv.toFixed(1) + " µV"; color: theme.text; font.pixelSize: 10; Layout.preferredWidth: 62; horizontalAlignment: Text.AlignRight }
                        Text { text: modelData.peak_latency_ms.toFixed(0) + " ms · n=" + modelData.epochs; color: theme.textMuted; font.pixelSize: 10; Layout.fillWidth: true; horizontalAlignment: Text.AlignRight }
                    }
                }
            }

            Rectangle { Layout.fillWidth: true; height: 1; color: theme.line; visible: session.erpModel.length > 0 }

            Column {
                Layout.fillWidth: true
                spacing: 4
                visible: session.responseModel.length > 0
                Text { text: "Stimulus responses"; color: theme.text; font.pixelSize: 12; font.weight: Font.DemiBold }
                Text { text: "Attention shift vs pre-stimulus baseline · sorted by strength"; color: theme.textMuted; font.pixelSize: 9 }
                Repeater {
                    model: session.responseModel
                    delegate: RowLayout {
                        required property var modelData
                        Layout.fillWidth: true
                        spacing: 6
                        Text { text: modelData.label; color: theme.text; font.pixelSize: 10; Layout.preferredWidth: 110; elide: Text.ElideRight }
                        Text { text: "×" + modelData.presentations; color: theme.textMuted; font.pixelSize: 10; Layout.preferredWidth: 26 }
                        Text { text: (modelData.mean_delta > 0 ? "+" : "") + modelData.mean_delta.toFixed(1); color: modelData.mean_delta >= 0 ? theme.success : theme.error; font.pixelSize: 10; Layout.preferredWidth: 44; horizontalAlignment: Text.AlignRight }
                        Text { text: "peak " + (modelData.mean_peak > 0 ? "+" : "") + modelData.mean_peak.toFixed(1); color: theme.textSecondary; font.pixelSize: 10; Layout.preferredWidth: 62; horizontalAlignment: Text.AlignRight }
                        Text { text: modelData.direction; color: modelData.direction === "rises" ? theme.cyan : modelData.direction === "falls" ? theme.violet : theme.textMuted; font.pixelSize: 10; Layout.fillWidth: true; horizontalAlignment: Text.AlignRight }
                    }
                }
            }

            Column {
                Layout.fillWidth: true
                spacing: 4
                visible: session.comparisonModel.length > 0
                Text { text: "A/B variants"; color: theme.text; font.pixelSize: 12; font.weight: Font.DemiBold }
                Repeater {
                    model: session.comparisonModel
                    delegate: RowLayout {
                        required property var modelData
                        Layout.fillWidth: true
                        spacing: 6
                        Text { text: modelData.variant + (modelData.is_control ? " · control" : ""); color: modelData.is_control ? theme.accent : theme.text; font.pixelSize: 10; Layout.preferredWidth: 110; elide: Text.ElideRight }
                        Text { text: "×" + modelData.presentations; color: theme.textMuted; font.pixelSize: 10; Layout.preferredWidth: 26 }
                        Text { text: (modelData.mean_delta > 0 ? "+" : "") + modelData.mean_delta.toFixed(1) + " ± " + modelData.std_delta.toFixed(1); color: theme.text; font.pixelSize: 10; Layout.preferredWidth: 84; horizontalAlignment: Text.AlignRight }
                        Text { text: modelData.is_control ? "" : "d = " + modelData.effect_vs_control.toFixed(2); color: Math.abs(modelData.effect_vs_control) > 0.8 ? theme.cyan : theme.textSecondary; font.pixelSize: 10; Layout.fillWidth: true; horizontalAlignment: Text.AlignRight }
                    }
                }
            }

            Rectangle { Layout.fillWidth: true; height: 1; color: theme.line; visible: session.comparisonModel.length > 0 }

            Column {
                Layout.fillWidth: true
                spacing: 4
                visible: session.annotationModel.length > 0
                Text { text: "Annotations"; color: theme.text; font.pixelSize: 12; font.weight: Font.DemiBold }
                Repeater {
                    model: session.annotationModel
                    delegate: RowLayout {
                        required property var modelData
                        Layout.fillWidth: true
                        spacing: 6
                        Text { text: modelData.time.toFixed(1) + " s"; color: theme.cyan; font.pixelSize: 10; Layout.preferredWidth: 52 }
                        Text { text: modelData.kind; color: theme.textMuted; font.pixelSize: 10; Layout.preferredWidth: 66; elide: Text.ElideRight }
                        Text { text: modelData.label; color: theme.text; font.pixelSize: 10; Layout.fillWidth: true; elide: Text.ElideRight }
                        Text {
                            text: "✕"
                            color: theme.textMuted
                            font.pixelSize: 10
                            MouseArea {
                                anchors.fill: parent
                                cursorShape: Qt.PointingHandCursor
                                onClicked: session.removeAnnotation(modelData.index)
                            }
                        }
                    }
                }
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
                text: "Heuristics, effect sizes, and ERP measurements are descriptive single-session statistics — not clinical or vendor-validated measurements. Export includes CSV, BIDS-like TSV, EDF, NPZ, JSON, ERP analysis, and a self-contained HTML report."
                color: theme.textMuted
                font.pixelSize: 9
                wrapMode: Text.WordWrap
            }
        }
    }
}
