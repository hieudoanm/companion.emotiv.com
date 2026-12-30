import QtQuick
import QtQuick.Layouts
import "../components"

RowLayout {
    spacing: 16

    // Acquisition source + hardware.
    Panel {
        Layout.fillWidth: true
        Layout.fillHeight: true

        ColumnLayout {
            anchors.fill: parent
            spacing: 12

            Column {
                Layout.fillWidth: true
                Text { text: "Appearance"; color: theme.text; font.pixelSize: 14; font.weight: Font.DemiBold }
                Text { text: "Interface and visualization palette — persisted across launches"; color: theme.textMuted; font.pixelSize: 11 }
            }

            RowLayout {
                Layout.fillWidth: true
                spacing: 10
                Rectangle {
                    Layout.fillWidth: true
                    Layout.preferredHeight: 40
                    radius: 10
                    color: theme.isDark ? theme.accentSoft : theme.surfaceAlt
                    border.width: 1
                    border.color: theme.isDark ? theme.accent : theme.border
                    Text {
                        anchors.centerIn: parent
                        text: "☾  Dark"
                        color: theme.text
                        font.pixelSize: 12
                        font.weight: Font.DemiBold
                    }
                    MouseArea {
                        anchors.fill: parent
                        cursorShape: Qt.PointingHandCursor
                        onClicked: theme.setMode("dark")
                    }
                }
                Rectangle {
                    Layout.fillWidth: true
                    Layout.preferredHeight: 40
                    radius: 10
                    color: !theme.isDark ? theme.accentSoft : theme.surfaceAlt
                    border.width: 1
                    border.color: !theme.isDark ? theme.accent : theme.border
                    Text {
                        anchors.centerIn: parent
                        text: "☀  Light"
                        color: theme.text
                        font.pixelSize: 12
                        font.weight: Font.DemiBold
                    }
                    MouseArea {
                        anchors.fill: parent
                        cursorShape: Qt.PointingHandCursor
                        onClicked: theme.setMode("light")
                    }
                }
            }

            Rectangle {
                Layout.fillWidth: true
                Layout.preferredHeight: 1
                color: theme.line
            }

            Column {
                Layout.fillWidth: true
                Text { text: "Acquisition source"; color: theme.text; font.pixelSize: 14; font.weight: Font.DemiBold }
                Text { text: "Replayed validation data or live Emotiv hardware through the Cortex service"; color: theme.textMuted; font.pixelSize: 11; wrapMode: Text.WordWrap; width: parent.width }
            }

            RowLayout {
                Layout.fillWidth: true
                spacing: 10
                Rectangle {
                    Layout.fillWidth: true
                    Layout.preferredHeight: 64
                    radius: 10
                    color: session.sourceKind === "replay" ? theme.accentSoft : theme.surfaceAlt
                    border.width: 1
                    border.color: session.sourceKind === "replay" ? theme.accent : theme.border
                    Column {
                        anchors.fill: parent
                        anchors.margins: 10
                        spacing: 2
                        Text { text: "STEW replay"; color: theme.text; font.pixelSize: 12; font.weight: Font.DemiBold }
                        Text { text: "Bundled real EPOC recordings · validation and development"; color: theme.textMuted; font.pixelSize: 10; width: parent.width; elide: Text.ElideRight }
                    }
                    MouseArea {
                        anchors.fill: parent
                        cursorShape: Qt.PointingHandCursor
                        onClicked: session.useReplay()
                    }
                }
                Rectangle {
                    Layout.fillWidth: true
                    Layout.preferredHeight: 64
                    radius: 10
                    color: session.sourceKind === "cortex" ? theme.accentSoft : theme.surfaceAlt
                    border.width: 1
                    border.color: session.sourceKind === "cortex" ? theme.accent : theme.border
                    Column {
                        anchors.fill: parent
                        anchors.margins: 10
                        spacing: 2
                        Text { text: "Live Emotiv hardware"; color: theme.text; font.pixelSize: 12; font.weight: Font.DemiBold }
                        Text { text: "Cortex service · requires EMOTIV_CLIENT_ID / EMOTIV_CLIENT_SECRET"; color: theme.textMuted; font.pixelSize: 10; width: parent.width; elide: Text.ElideRight }
                    }
                    MouseArea {
                        anchors.fill: parent
                        cursorShape: Qt.PointingHandCursor
                        onClicked: session.connectCortex()
                    }
                }
            }

            Rectangle {
                Layout.fillWidth: true
                Layout.preferredHeight: cortexCol.implicitHeight + 20
                radius: 10
                color: theme.surfaceAlt
                border.width: 1
                border.color: theme.border
                Column {
                    id: cortexCol
                    anchors.fill: parent
                    anchors.margins: 10
                    spacing: 3
                    Row {
                        spacing: 7
                        Rectangle {
                            width: 7; height: 7; radius: 4
                            anchors.verticalCenter: parent.verticalCenter
                            color: session.cortexStatus === "streaming" || session.cortexStatus === "ready" ? theme.success : session.cortexStatus === "error" ? theme.error : theme.textMuted
                        }
                        Text { text: "Cortex status: " + session.cortexStatus; color: theme.textSecondary; font.pixelSize: 11; font.weight: Font.Medium }
                    }
                    Text {
                        visible: session.cortexError !== ""
                        width: parent.width
                        text: session.cortexError
                        color: theme.error
                        font.pixelSize: 10
                        wrapMode: Text.WordWrap
                    }
                    Text {
                        width: parent.width
                        text: "Hardware path: EMOTIV Launcher must be running locally (ws://127.0.0.1:6868). Approve access in the launcher on first connect."
                        color: theme.textMuted
                        font.pixelSize: 9
                        wrapMode: Text.WordWrap
                    }
                }
            }

            Rectangle {
                Layout.fillWidth: true
                Layout.preferredHeight: integrationCol.implicitHeight + 20
                radius: 10
                color: theme.surfaceAlt
                border.width: 1
                border.color: theme.border
                Column {
                    id: integrationCol
                    anchors.fill: parent
                    anchors.margins: 10
                    spacing: 7
                    Text { text: "Open integrations"; color: theme.text; font.pixelSize: 12; font.weight: Font.DemiBold }
                    RowLayout {
                        width: parent.width
                        spacing: 7
                        ActionButton {
                            Layout.preferredWidth: 64
                            text: session.apiEnabled ? "API on" : "API"
                            onClicked: session.apiEnabled ? session.disableLocalApi() : session.enableLocalApi()
                        }
                        Text { text: session.apiEnabled ? "localhost:" + session.apiPort : "local JSON API off"; color: theme.textMuted; font.pixelSize: 10; Layout.fillWidth: true; elide: Text.ElideRight }
                    }
                    RowLayout {
                        width: parent.width
                        spacing: 7
                        ActionButton {
                            Layout.preferredWidth: 64
                            text: session.oscEnabled ? "OSC on" : "OSC"
                            onClicked: session.oscEnabled ? session.disableOsc() : session.configureOsc("127.0.0.1", 57120)
                        }
                        Text { text: session.oscEnabled ? session.oscTarget : "OSC metrics off"; color: theme.textMuted; font.pixelSize: 10; Layout.fillWidth: true; elide: Text.ElideRight }
                    }
                    RowLayout {
                        width: parent.width
                        spacing: 7
                        ActionButton {
                            Layout.preferredWidth: 64
                            text: session.mobileCompanionActive ? "Mobile on" : "Mobile"
                            onClicked: session.mobileCompanionActive ? session.disableMobileCompanion() : session.enableMobileCompanion()
                        }
                        Text { text: session.mobileCompanionActive ? "LAN viewer live" : "phone/tablet companion off"; color: theme.textMuted; font.pixelSize: 10; Layout.fillWidth: true; elide: Text.ElideRight }
                    }
                    RowLayout {
                        width: parent.width
                        spacing: 7
                        Text { text: "Team server"; color: theme.textMuted; font.pixelSize: 10 }
                        Rectangle {
                            Layout.fillWidth: true
                            height: 26
                            radius: 6
                            color: theme.surfaceAlt
                            border.width: 1
                            border.color: theme.line
                            TextInput {
                                id: hubUrlInput
                                anchors.fill: parent
                                anchors.margins: 6
                                color: theme.text
                                font.pixelSize: 10
                                text: session.hubUrl
                                clip: true
                                selectByMouse: true
                            }
                            Text { anchors.centerIn: parent; visible: !hubUrlInput.text; text: "https://hub.example.com:8770"; color: theme.textMuted; font.pixelSize: 10 }
                        }
                    }
                    RowLayout {
                        width: parent.width
                        spacing: 7
                        Rectangle {
                            Layout.fillWidth: true
                            height: 26
                            radius: 6
                            color: theme.surfaceAlt
                            border.width: 1
                            border.color: theme.line
                            TextInput {
                                id: hubTokenInput
                                anchors.fill: parent
                                anchors.margins: 6
                                color: theme.text
                                font.pixelSize: 10
                                echoMode: TextInput.Password
                                clip: true
                                selectByMouse: true
                            }
                            Text { anchors.centerIn: parent; visible: !hubTokenInput.text; text: "oeh_… member token"; color: theme.textMuted; font.pixelSize: 10 }
                        }
                        ActionButton {
                            Layout.preferredWidth: 72
                            text: "Save"
                            onClicked: session.configureHub(hubUrlInput.text, hubTokenInput.text)
                        }
                        ActionButton {
                            Layout.preferredWidth: 80
                            text: "Publish"
                            onClicked: session.publishToHub()
                        }
                    }
                    RowLayout {
                        width: parent.width
                        spacing: 7
                        ActionButton {
                            Layout.preferredWidth: 64
                            text: session.hubLiveActive ? "Relay on" : "Relay"
                            onClicked: session.hubLiveActive ? session.disableHubLiveRelay() : session.enableHubLiveRelay()
                        }
                        Text { text: session.hubLiveActive ? "live state publishing — companions connect from anywhere" : "anywhere companion access off — LAN-only"; color: theme.textMuted; font.pixelSize: 10; Layout.fillWidth: true; elide: Text.ElideRight }
                    }
                    Text { text: session.hubConfigured ? "self-hosted team server configured — Publish uploads the last export; Relay streams live state for companions anywhere" : "optional self-hosted hub for team archiving — publish is always manual"; color: theme.textMuted; font.pixelSize: 10; width: parent.width; wrapMode: Text.WordWrap }
                }
            }

            Rectangle {
                Layout.fillWidth: true
                Layout.preferredHeight: mobileCol.implicitHeight + 20
                visible: session.mobileCompanionActive
                radius: 10
                color: theme.surfaceAlt
                border.width: 1
                border.color: theme.accent
                Column {
                    id: mobileCol
                    anchors.fill: parent
                    anchors.margins: 10
                    spacing: 6
                    Text { text: "Mobile companion — pairing URL"; color: theme.text; font.pixelSize: 12; font.weight: Font.DemiBold }
                    Text {
                        width: parent.width
                        text: session.mobileCompanionUrl
                        color: theme.accent
                        font.pixelSize: 11
                        wrapMode: Text.WrapAnywhere
                        font.family: "monospace"
                    }
                    Text {
                        width: parent.width
                        text: "Open this URL on a phone or tablet sharing the network. The token in the link pairs the device; data never leaves the LAN. Tap the link, then bookmark or add to home screen."
                        color: theme.textMuted
                        font.pixelSize: 10
                        wrapMode: Text.WordWrap
                    }
                }
            }

            Item { Layout.fillHeight: true }

            Text {
                width: parent.width
                Layout.fillWidth: true
                text: "Live hardware makes feedback contingent on the participant's own EEG. Replay mode is non-contingent and intended for software validation only."
                color: theme.textMuted
                font.pixelSize: 9
                wrapMode: Text.WordWrap
            }
        }
    }

    // Participants.
    Panel {
        Layout.fillWidth: true
        Layout.fillHeight: true

        ColumnLayout {
            anchors.fill: parent
            spacing: 12

            Column {
                Layout.fillWidth: true
                Text { text: "Participants"; color: theme.text; font.pixelSize: 14; font.weight: Font.DemiBold }
                Text { text: "Pseudonymous local registry — sessions are grouped per participant"; color: theme.textMuted; font.pixelSize: 11 }
            }

            RowLayout {
                Layout.fillWidth: true
                spacing: 8
                Rectangle {
                    Layout.fillWidth: true
                    Layout.preferredHeight: 32
                    radius: 8
                    color: theme.surfaceAlt
                    border.width: 1
                    border.color: theme.border
                    TextInput {
                        id: participantInput
                        anchors.fill: parent
                        anchors.leftMargin: 10
                        anchors.rightMargin: 10
                        verticalAlignment: TextInput.AlignVCenter
                        color: theme.text
                        font.pixelSize: 12
                        clip: true
                        Text {
                            anchors.verticalCenter: parent.verticalCenter
                            visible: !participantInput.text
                            text: "New participant label…"
                            color: theme.textMuted
                            font.pixelSize: 12
                        }
                    }
                }
                ActionButton {
                    Layout.preferredWidth: 76
                    primary: true
                    text: "Create"
                    onClicked: {
                        session.createParticipant(participantInput.text)
                        participantInput.text = ""
                    }
                }
            }

            Repeater {
                model: session.participantModel
                delegate: Rectangle {
                    required property var modelData
                    Layout.fillWidth: true
                    Layout.preferredHeight: 40
                    radius: 8
                    color: session.participantId === modelData.id ? theme.accentSoft : "transparent"
                    border.width: 1
                    border.color: session.participantId === modelData.id ? theme.accent : theme.line
                    RowLayout {
                        anchors.fill: parent
                        anchors.leftMargin: 10
                        anchors.rightMargin: 10
                        Text { text: modelData.id; color: theme.text; font.pixelSize: 12; font.weight: Font.Medium; Layout.fillWidth: true }
                        Text { text: modelData.sessions + " sessions"; color: theme.textMuted; font.pixelSize: 10 }
                    }
                    MouseArea {
                        anchors.fill: parent
                        cursorShape: Qt.PointingHandCursor
                        onClicked: session.setParticipant(modelData.id)
                    }
                }
            }

            Text {
                visible: session.participantModel.length === 0
                text: "No participants yet — exports are saved anonymously"
                color: theme.textMuted
                font.pixelSize: 10
            }

            Item { Layout.fillHeight: true }

            Text {
                width: parent.width
                Layout.fillWidth: true
                text: "Active: " + (session.participantId || "anonymous")
                color: theme.textSecondary
                font.pixelSize: 10
                elide: Text.ElideRight
            }
        }
    }

    // Experiment design.
    Panel {
        Layout.fillWidth: true
        Layout.fillHeight: true

        ColumnLayout {
            anchors.fill: parent
            spacing: 12

            Column {
                Layout.fillWidth: true
                Text { text: "Experiment design"; color: theme.text; font.pixelSize: 14; font.weight: Font.DemiBold }
                Text { text: "Versioned JSON protocols — phases, feedback targets, tasks, sham conditions"; color: theme.textMuted; font.pixelSize: 11; wrapMode: Text.WordWrap; width: parent.width }
            }

            Rectangle {
                Layout.fillWidth: true
                Layout.preferredHeight: 52
                radius: 10
                color: theme.surfaceAlt
                border.width: 1
                border.color: theme.border
                Column {
                    anchors.fill: parent
                    anchors.margins: 10
                    spacing: 2
                    Text { text: session.experimentName; color: theme.text; font.pixelSize: 12; font.weight: Font.DemiBold; elide: Text.ElideRight; width: parent.width }
                    Text { text: "Current experiment"; color: theme.textMuted; font.pixelSize: 10 }
                }
            }

            Repeater {
                model: session.phaseModel
                delegate: RowLayout {
                    required property var modelData
                    Layout.fillWidth: true
                    spacing: 8
                    Text { text: modelData.n; color: theme.accent; font.pixelSize: 10; font.weight: Font.Bold; Layout.preferredWidth: 20 }
                    Text { text: modelData.title; color: theme.text; font.pixelSize: 11; Layout.preferredWidth: 80; elide: Text.ElideRight }
                    Text {
                        text: (modelData.feedback ? "feedback" : "no feedback") + (modelData.task && modelData.task !== "none" ? " · " + modelData.task : "")
                        color: theme.textMuted
                        font.pixelSize: 10
                        Layout.fillWidth: true
                        elide: Text.ElideRight
                    }
                }
            }

            RowLayout {
                Layout.fillWidth: true
                spacing: 8
                Rectangle {
                    Layout.fillWidth: true
                    Layout.preferredHeight: 32
                    radius: 8
                    color: theme.surfaceAlt
                    border.width: 1
                    border.color: theme.border
                    TextInput {
                        id: experimentInput
                        anchors.fill: parent
                        anchors.leftMargin: 10
                        anchors.rightMargin: 10
                        verticalAlignment: TextInput.AlignVCenter
                        color: theme.text
                        font.pixelSize: 11
                        clip: true
                        Text {
                            anchors.verticalCenter: parent.verticalCenter
                            visible: !experimentInput.text
                            text: "Path to experiment.json…"
                            color: theme.textMuted
                            font.pixelSize: 11
                        }
                    }
                }
                ActionButton {
                    Layout.preferredWidth: 64
                    text: "Load"
                    onClicked: {
                        if (session.loadExperiment(experimentInput.text))
                            experimentInput.text = ""
                    }
                }
            }

            ActionButton {
                Layout.fillWidth: true
                text: "Save current experiment design"
                onClicked: session.saveCurrentExperiment()
            }

            Item { Layout.fillHeight: true }
        }
    }
}
