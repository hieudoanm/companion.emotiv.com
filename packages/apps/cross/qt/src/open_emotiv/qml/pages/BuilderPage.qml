import QtQuick
import QtQuick.Layouts
import "../components"

// Visual experiment builder — the local answer to Emotiv Studio's protocol
// designer. Edits go through the controller's coercion-validated slots, so a
// broken intermediate state can never reach the acquisition engine.
RowLayout {
    spacing: 16

    Component.onCompleted: session.builderOpen()

    function commitPhase(key, field, input) {
        session.builderUpdatePhase(key, field, input.text)
        input.focus = false
    }

    // -- left: phase sequence editor ------------------------------------------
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
                    Text { text: "Phase sequence"; color: theme.text; font.pixelSize: 14; font.weight: Font.DemiBold }
                    Text {
                        text: session.builderRows.length + " phases · " + Math.round(session.builderTotalDuration / 60 * 10) / 10 + " min total" + (session.builderDirty ? " · unsaved changes" : "")
                        color: session.builderDirty ? theme.warning : theme.textMuted
                        font.pixelSize: 11
                    }
                }
                ActionButton {
                    Layout.preferredWidth: 96
                    compact: true
                    primary: true
                    text: "+ Add phase"
                    onClicked: session.builderAddPhase()
                }
            }

            Rectangle { Layout.fillWidth: true; height: 1; color: theme.line }

            Flickable {
                Layout.fillWidth: true
                Layout.fillHeight: true
                contentHeight: phaseColumn.height
                clip: true
                boundsBehavior: Flickable.StopAtBounds

                Column {
                    id: phaseColumn
                    width: parent.width
                    spacing: 8

                    Repeater {
                        model: session.builderRows
                        delegate: Rectangle {
                            required property var modelData
                            width: phaseColumn.width
                            height: phaseCard.height + 20
                            radius: 10
                            color: theme.surfaceAlt
                            border.width: 1
                            border.color: theme.line

                            Column {
                                id: phaseCard
                                anchors.left: parent.left
                                anchors.right: parent.right
                                anchors.top: parent.top
                                anchors.margins: 10
                                spacing: 7

                                RowLayout {
                                    width: phaseCard.width
                                    spacing: 8
                                    Text {
                                        text: (modelData.index + 1) + " · " + modelData.key
                                        color: theme.textMuted
                                        font.pixelSize: 10
                                        font.weight: Font.Medium
                                        Layout.preferredWidth: 110
                                        elide: Text.ElideRight
                                    }
                                    Rectangle {
                                        Layout.fillWidth: true
                                        height: 28
                                        radius: 6
                                        color: theme.surface
                                        border.width: 1
                                        border.color: titleInput.activeFocus ? theme.accent : theme.line
                                        TextInput {
                                            id: titleInput
                                            anchors.fill: parent
                                            anchors.leftMargin: 8
                                            anchors.rightMargin: 8
                                            verticalAlignment: TextInput.AlignVCenter
                                            text: modelData.title
                                            color: theme.text
                                            font.pixelSize: 12
                                            selectByMouse: true
                                            onEditingFinished: session.builderUpdatePhase(modelData.key, "title", text)
                                        }
                                    }
                                    Rectangle {
                                        Layout.preferredWidth: 74
                                        height: 28
                                        radius: 6
                                        color: theme.surface
                                        border.width: 1
                                        border.color: durationInput.activeFocus ? theme.accent : theme.line
                                        TextInput {
                                            id: durationInput
                                            anchors.fill: parent
                                            anchors.leftMargin: 8
                                            anchors.rightMargin: 8
                                            verticalAlignment: TextInput.AlignVCenter
                                            text: modelData.duration
                                            color: theme.text
                                            font.pixelSize: 12
                                            selectByMouse: true
                                            validator: DoubleValidator { bottom: 1 }
                                            onEditingFinished: session.builderUpdatePhase(modelData.key, "duration", text)
                                        }
                                        Text {
                                            anchors.right: parent.right
                                            anchors.rightMargin: 8
                                            anchors.verticalCenter: parent.verticalCenter
                                            text: "s"
                                            color: theme.textMuted
                                            font.pixelSize: 10
                                            visible: !durationInput.activeFocus
                                        }
                                    }
                                    // Reorder / remove controls.
                                    Text {
                                        text: "↑"
                                        color: modelData.first ? theme.line : theme.cyan
                                        font.pixelSize: 14
                                        MouseArea {
                                            anchors.fill: parent
                                            enabled: !modelData.first
                                            cursorShape: enabled ? Qt.PointingHandCursor : Qt.ArrowCursor
                                            onClicked: session.builderMovePhase(modelData.key, -1)
                                        }
                                    }
                                    Text {
                                        text: "↓"
                                        color: modelData.last ? theme.line : theme.cyan
                                        font.pixelSize: 14
                                        MouseArea {
                                            anchors.fill: parent
                                            enabled: !modelData.last
                                            cursorShape: enabled ? Qt.PointingHandCursor : Qt.ArrowCursor
                                            onClicked: session.builderMovePhase(modelData.key, 1)
                                        }
                                    }
                                    Text {
                                        text: "×"
                                        color: theme.error
                                        font.pixelSize: 14
                                        font.weight: Font.Bold
                                        MouseArea {
                                            anchors.fill: parent
                                            cursorShape: Qt.PointingHandCursor
                                            onClicked: session.builderRemovePhase(modelData.key)
                                        }
                                    }
                                }

                                RowLayout {
                                    width: phaseCard.width
                                    spacing: 8
                                    // Task picker cycle.
                                    Rectangle {
                                        Layout.preferredWidth: 92
                                        height: 24
                                        radius: 6
                                        color: modelData.task !== "none" ? theme.accentSoft : theme.surface
                                        border.width: 1
                                        border.color: modelData.task !== "none" ? theme.accent : theme.line
                                        Text {
                                            anchors.centerIn: parent
                                            text: "task: " + modelData.task
                                            color: modelData.task !== "none" ? theme.accent : theme.textSecondary
                                            font.pixelSize: 10
                                            font.weight: Font.Medium
                                        }
                                        MouseArea {
                                            anchors.fill: parent
                                            cursorShape: Qt.PointingHandCursor
                                            onClicked: {
                                                var order = ["none", "cpt", "nback", "oddball"]
                                                var next = order[(order.indexOf(modelData.task) + 1) % order.length]
                                                session.builderUpdatePhase(modelData.key, "task", next)
                                            }
                                        }
                                    }
                                    Rectangle {
                                        Layout.preferredWidth: 82
                                        height: 24
                                        radius: 6
                                        color: modelData.feedback ? theme.accentSoft : theme.surface
                                        border.width: 1
                                        border.color: modelData.feedback ? theme.accent : theme.line
                                        Text {
                                            anchors.centerIn: parent
                                            text: modelData.feedback ? "feedback ✓" : "feedback"
                                            color: modelData.feedback ? theme.accent : theme.textSecondary
                                            font.pixelSize: 10
                                        }
                                        MouseArea {
                                            anchors.fill: parent
                                            cursorShape: Qt.PointingHandCursor
                                            onClicked: session.builderUpdatePhase(modelData.key, "feedback", modelData.feedback ? "false" : "true")
                                        }
                                    }
                                    Rectangle {
                                        Layout.preferredWidth: 66
                                        height: 24
                                        radius: 6
                                        visible: modelData.feedback
                                        color: modelData.sham ? theme.violetSoft : theme.surface
                                        border.width: 1
                                        border.color: modelData.sham ? theme.violet : theme.line
                                        Text {
                                            anchors.centerIn: parent
                                            text: modelData.sham ? "sham ✓" : "sham"
                                            color: modelData.sham ? theme.violet : theme.textSecondary
                                            font.pixelSize: 10
                                        }
                                        MouseArea {
                                            anchors.fill: parent
                                            cursorShape: Qt.PointingHandCursor
                                            onClicked: session.builderUpdatePhase(modelData.key, "sham", modelData.sham ? "false" : "true")
                                        }
                                    }
                                    Rectangle {
                                        Layout.preferredWidth: 76
                                        height: 24
                                        radius: 6
                                        color: theme.surface
                                        border.width: 1
                                        border.color: theme.line
                                        Text {
                                            anchors.centerIn: parent
                                            text: modelData.condition + " cond"
                                            color: theme.textSecondary
                                            font.pixelSize: 10
                                        }
                                        MouseArea {
                                            anchors.fill: parent
                                            cursorShape: Qt.PointingHandCursor
                                            onClicked: session.builderUpdatePhase(modelData.key, "condition", modelData.condition === "low" ? "high" : "low")
                                        }
                                    }
                                    Text {
                                        visible: modelData.stimuli !== 0
                                        text: modelData.stimuli > 0 ? "▸ " + modelData.stimuli + " stimuli" : modelData.stimuli === -1 ? "▸ stimulus file" : ""
                                        color: theme.cyan
                                        font.pixelSize: 10
                                    }
                                    Item { Layout.fillWidth: true }
                                }

                                Rectangle {
                                    width: phaseCard.width
                                    height: 26
                                    radius: 6
                                    color: theme.surface
                                    border.width: 1
                                    border.color: instructionInput.activeFocus ? theme.accent : theme.line
                                    TextInput {
                                        id: instructionInput
                                        anchors.fill: parent
                                        anchors.leftMargin: 8
                                        anchors.rightMargin: 8
                                        verticalAlignment: TextInput.AlignVCenter
                                        text: modelData.instruction
                                        color: theme.textSecondary
                                        font.pixelSize: 11
                                        selectByMouse: true
                                        onEditingFinished: session.builderUpdatePhase(modelData.key, "instruction", text)
                                        Text {
                                            anchors.verticalCenter: parent.verticalCenter
                                            text: "Participant instruction…"
                                            color: theme.textMuted
                                            font.pixelSize: 11
                                            visible: !instructionInput.text && !instructionInput.activeFocus
                                        }
                                    }
                                }
                            }
                        }
                    }

                    Text {
                        visible: session.builderRows.length === 0
                        text: "No phases — add one to begin the protocol"
                        color: theme.textMuted
                        font.pixelSize: 12
                    }
                }
            }
        }
    }

    // -- right: protocol metadata, validation, actions -------------------------
    Panel {
        Layout.preferredWidth: 340
        Layout.fillHeight: true

        ColumnLayout {
            anchors.fill: parent
            spacing: 10

            Column {
                Layout.fillWidth: true
                Text { text: "Protocol"; color: theme.text; font.pixelSize: 14; font.weight: Font.DemiBold }
                Text { text: "Experiment identity and validation"; color: theme.textMuted; font.pixelSize: 11 }
            }

            Rectangle {
                Layout.fillWidth: true
                height: 30
                radius: 7
                color: theme.surfaceAlt
                border.width: 1
                border.color: nameInput.activeFocus ? theme.accent : theme.line
                TextInput {
                    id: nameInput
                    anchors.fill: parent
                    anchors.leftMargin: 9
                    anchors.rightMargin: 9
                    verticalAlignment: TextInput.AlignVCenter
                    text: session.builderName
                    color: theme.text
                    font.pixelSize: 12
                    font.weight: Font.Medium
                    selectByMouse: true
                    onEditingFinished: session.builderUpdateSpec("name", text)
                }
            }

            // Validation errors — hard blockers for apply/save.
            Column {
                Layout.fillWidth: true
                spacing: 4
                visible: session.builderErrors.length > 0
                Text { text: "Errors — must fix before applying"; color: theme.error; font.pixelSize: 11; font.weight: Font.DemiBold }
                Repeater {
                    model: session.builderErrors
                    delegate: Text {
                        required property var modelData
                        width: parent.width
                        text: "• " + modelData
                        color: theme.error
                        font.pixelSize: 10
                        wrapMode: Text.WordWrap
                    }
                }
            }

            // Design hints — non-fatal authoring guidance.
            Column {
                Layout.fillWidth: true
                spacing: 4
                visible: session.builderHints.length > 0
                Text { text: "Design hints"; color: theme.warning; font.pixelSize: 11; font.weight: Font.DemiBold }
                Repeater {
                    model: session.builderHints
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

            Rectangle { Layout.fillWidth: true; height: 1; color: theme.line }

            Column {
                Layout.fillWidth: true
                spacing: 5
                Text { text: "Stimuli"; color: theme.text; font.pixelSize: 12; font.weight: Font.DemiBold }
                Text {
                    width: parent.width
                    text: "Attach media stimulus sets per phase by editing the experiment JSON — inline `stimuli` objects or a path to a stimulus-set file. The example protocol `media-exposure-ab.json` is a working template."
                    color: theme.textMuted
                    font.pixelSize: 10
                    wrapMode: Text.WordWrap
                }
            }

            Item { Layout.fillHeight: true }

            ActionButton {
                Layout.fillWidth: true
                primary: true
                text: "Apply as active experiment"
                onClicked: session.builderApply()
            }
            RowLayout {
                Layout.fillWidth: true
                spacing: 8
                ActionButton {
                    Layout.fillWidth: true
                    compact: true
                    text: "Save JSON"
                    onClicked: session.builderSave("experiments/gui-built-experiment.json")
                }
                ActionButton {
                    Layout.fillWidth: true
                    compact: true
                    text: "Reload active"
                    onClicked: session.builderOpen()
                }
            }
            Text {
                Layout.fillWidth: true
                text: "Save writes to experiments/gui-built-experiment.json inside the app package — a versioned, shareable protocol document."
                color: theme.textMuted
                font.pixelSize: 9
                wrapMode: Text.WordWrap
            }
        }
    }
}
