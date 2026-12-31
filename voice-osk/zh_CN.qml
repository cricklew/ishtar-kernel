// Copyright (C) 2021 The Qt Company Ltd.
// SPDX-License-Identifier: LicenseRef-Qt-Commercial OR GPL-3.0-only

// Modified by cricklew for local voice input, 2026-12-31.
import QtQuick
import QtQuick.Layouts
import QtQuick.VirtualKeyboard
import QtQuick.VirtualKeyboard.Components

KeyboardLayout {
    function createInputMethod() {
        return Qt.createQmlObject('import QtQuick; import QtQuick.VirtualKeyboard.Plugins; PinyinInputMethod {}', parent, "inputMethod.qml")
    }
    function prewarmVoice() {
        var req = new XMLHttpRequest()
        req.open("POST", "http://127.0.0.1:17893/prewarm", true)
        req.setRequestHeader("X-Voice-Key", "1")
        req.send()
    }
    function cancelVoice() {
        if (voiceKey.recording) {
            voiceKey.recording = false
            var req = new XMLHttpRequest()
            req.open("POST", "http://127.0.0.1:17893/cancel", true)
            req.setRequestHeader("X-Voice-Key", "1")
            req.send()
        }
    }
    Component.onCompleted: {
        if (keyboard.active)
            prewarmVoice()
    }
    Connections {
        target: keyboard
        function onActiveChanged() {
            if (keyboard.active)
                prewarmVoice()
            else
                cancelVoice()
        }
    }
    sharedLayouts: ['symbols']
    keyWeight: 160
    readonly property real normalKeyWidth: normalKey.width
    readonly property real functionKeyWidth: mapFromItem(normalKey, normalKey.width / 2, 0).x
    KeyboardRow {
        Key {
            key: Qt.Key_Q
            text: "q"
        }
        Key {
            id: normalKey
            key: Qt.Key_W
            text: "w"
        }
        Key {
            key: Qt.Key_E
            text: "e"
        }
        Key {
            key: Qt.Key_R
            text: "r"
        }
        Key {
            key: Qt.Key_T
            text: "t"
        }
        Key {
            key: Qt.Key_Y
            text: "y"
        }
        Key {
            key: Qt.Key_U
            text: "u"
        }
        Key {
            key: Qt.Key_I
            text: "i"
        }
        Key {
            key: Qt.Key_O
            text: "o"
        }
        Key {
            key: Qt.Key_P
            text: "p"
        }
    }
    KeyboardRow {
        KeyboardRow {
            Layout.preferredWidth: functionKeyWidth
            Layout.fillWidth: false
            FillerKey {
            }
            Key {
                key: Qt.Key_A
                text: "a"
                weight: normalKeyWidth
                Layout.fillWidth: false
            }
        }
        Key {
            key: Qt.Key_S
            text: "s"
        }
        Key {
            key: Qt.Key_D
            text: "d"
        }
        Key {
            key: Qt.Key_F
            text: "f"
        }
        Key {
            key: Qt.Key_G
            text: "g"
        }
        Key {
            key: Qt.Key_H
            text: "h"
        }
        Key {
            key: Qt.Key_J
            text: "j"
        }
        Key {
            key: Qt.Key_K
            text: "k"
        }
        KeyboardRow {
            Layout.preferredWidth: functionKeyWidth
            Layout.fillWidth: false
            Key {
                key: Qt.Key_L
                text: "l"
                weight: normalKeyWidth
                Layout.fillWidth: false
            }
            FillerKey {
            }
        }
    }
    KeyboardRow {
        Key {
            weight: functionKeyWidth
            Layout.fillWidth: false
            enabled: InputContext.preeditText.length > 0
            key: Qt.Key_Apostrophe
            text: "'"
        }
        Key {
            key: Qt.Key_Z
            text: "z"
        }
        Key {
            key: Qt.Key_X
            text: "x"
        }
        Key {
            key: Qt.Key_C
            text: "c"
        }
        Key {
            key: Qt.Key_V
            text: "v"
        }
        Key {
            key: Qt.Key_B
            text: "b"
        }
        Key {
            key: Qt.Key_N
            text: "n"
        }
        Key {
            key: Qt.Key_M
            text: "m"
        }
        BackspaceKey {
            weight: functionKeyWidth
            Layout.fillWidth: false
        }
    }
    KeyboardRow {
        SymbolModeKey {
            weight: functionKeyWidth
            Layout.fillWidth: false
        }
        ChangeLanguageKey {
            weight: normalKeyWidth
            Layout.fillWidth: false
        }
        Key {
            id: voiceKey
            property bool recording: false
            property bool recognizing: false
            property bool failed: false
            property bool errorTimerRunning: false
            key: Qt.Key_unknown
            text: ""
            functionKey: true
            noKeyEvent: true
            weight: normalKeyWidth
            Layout.fillWidth: false
            highlighted: recording || recognizing || failed
            displayText: recording ? "\u25CF" : (recognizing ? "\u2026" : (failed ? "!" : "\uD83C\uDFA4"))
            onPressedChanged: {
                if (pressed) {
                    if (recognizing || (InputContext.inputMethodHints & (Qt.ImhHiddenText | Qt.ImhSensitiveData)))
                        return
                    failed = false
                    recording = true
                    var startReq = new XMLHttpRequest()
                    startReq.open("POST", "http://127.0.0.1:17893/start", true)
                    startReq.setRequestHeader("X-Voice-Key", "1")
                    startReq.send()
                } else if (recording) {
                    recording = false
                    recognizing = true
                    var stopReq = new XMLHttpRequest()
                    stopReq.onreadystatechange = function() {
                        if (stopReq.readyState === 4) {
                            recognizing = false
                            if (stopReq.status === 200) {
                                var text = stopReq.responseText.trim()
                                if (text.length > 0 && keyboard.active && !(InputContext.inputMethodHints & (Qt.ImhHiddenText | Qt.ImhSensitiveData))) {
                                    InputContext.commit(text)
                                }
                            } else {
                                failed = true
                                if (!errorTimerRunning) {
                                    errorTimerRunning = true
                                    errorTimer.restart()
                                }
                            }
                        }
                    }
                    stopReq.open("POST", "http://127.0.0.1:17893/stop", true)
                    stopReq.setRequestHeader("X-Voice-Key", "1")
                    stopReq.send()
                }
            }
            Timer {
                id: errorTimer
                interval: 1500
                onTriggered: {
                    voiceKey.failed = false
                    voiceKey.errorTimerRunning = false
                }
            }
            Component.onDestruction: {
                if (voiceKey.recording) {
                    voiceKey.recording = false
                    var cancelReq = new XMLHttpRequest()
                    cancelReq.open("POST", "http://127.0.0.1:17893/cancel", true)
                    cancelReq.setRequestHeader("X-Voice-Key", "1")
                    cancelReq.send()
                }
            }
        }
        Key {
            key: Qt.Key_Comma
            weight: normalKeyWidth
            Layout.fillWidth: false
            text: "\uFF0C"
            smallText: "\u2699"
            smallTextVisible: keyboard.isFunctionPopupListAvailable()
            highlighted: true
        }
        SpaceKey {
        }
        Key {
            key: Qt.Key_Period
            weight: normalKeyWidth
            Layout.fillWidth: false
            text: "\uFF0E"
            alternativeKeys: "\uFF1B\u3001\uFF0E\uFF1A\u3002？！"
            smallText: "!?"
            smallTextVisible: true
            highlighted: true
        }
        HideKeyboardKey {
            weight: normalKeyWidth
            Layout.fillWidth: false
        }
        EnterKey {
            weight: functionKeyWidth
            Layout.fillWidth: false
        }
    }
}
