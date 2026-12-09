// Ayo — écran de connexion SDDM (Qt 6)
// Papier pointillé, encre, ombres pleines décalées.
import QtQuick 2.15

Rectangle {
    id: root
    width: 1920
    height: 1080
    color: paper

    // Palette
    readonly property color ink: "#22223A"
    readonly property color paper: "#FBF7EE"
    readonly property color mandarine: "#FF8A3D"
    readonly property color beurre: "#FFD86B"
    readonly property color lilas: "#B9A6F5"
    readonly property color rose: "#FF9FB2"
    readonly property color note: "#B4400E"

    // Échelle : tout est dessiné pour du 1920×1080
    readonly property real u: Math.max(0.7, Math.min(width / 1920, height / 1080))

    property var users: []
    property int userIndex: 0
    property var sessions: []
    property int sessionIndex: sessionModel.lastIndex >= 0 ? sessionModel.lastIndex : 0
    property bool failed: false
    property bool busy: false

    // Pas de liste d'utilisateurs (SDDM masque les comptes, LDAP…) : on tape l'identifiant
    readonly property bool manualUser: users.length === 0
    readonly property string currentUser: manualUser ? userField.text.trim() : users[userIndex].name
    readonly property string currentLabel: {
        if (users.length === 0) return userModel.lastUser
        var u = users[userIndex]
        return (u.realName && u.realName.length > 0) ? u.realName.split(" ")[0] : u.name
    }
    readonly property string initials: {
        var src = !manualUser && users[userIndex].realName ? users[userIndex].realName : currentUser
        if (!src) return "?"
        var parts = src.trim().split(/\s+/)
        var s = parts[0].charAt(0)
        if (parts.length > 1) s += parts[parts.length - 1].charAt(0)
        return s.toUpperCase()
    }

    function doLogin() {
        if (busy) return
        if (currentUser.length === 0) {
            userField.forceActiveFocus()
            return
        }
        busy = true
        failed = false
        sddm.login(currentUser, password.text, sessionIndex)
    }

    FontLoader { id: kalam; source: "fonts/Kalam-Bold.ttf" }
    FontLoader { source: "fonts/Nunito-Regular.ttf" }
    FontLoader { source: "fonts/Nunito-SemiBold.ttf" }
    FontLoader { source: "fonts/Nunito-ExtraBold.ttf" }
    FontLoader { source: "fonts/Caveat-Bold.ttf" }

    Connections {
        target: sddm
        function onLoginFailed() {
            root.busy = false
            root.failed = true
            password.text = ""
            password.forceActiveFocus()
        }
        function onLoginSucceeded() { root.busy = false }
    }

    // Lecture des utilisateurs et des sessions
    Item {
        visible: false
        Repeater {
            model: userModel
            delegate: Item {
                Component.onCompleted: {
                    var list = root.users.slice()
                    list[index] = { name: model.name, realName: model.realName }
                    root.users = list
                    if (model.name === userModel.lastUser) root.userIndex = index
                }
            }
        }
        Repeater {
            model: sessionModel
            delegate: Item {
                Component.onCompleted: {
                    var list = root.sessions.slice()
                    list[index] = model.name
                    root.sessions = list
                }
            }
        }
    }

    // Bouton en relief réutilisable (u = échelle, passée par l'appelant)
    component AyoButton: Item {
        id: btn
        property real u: 1
        property color ink: "#22223A"
        property color fill: "#FFFFFF"
        property string label: ""
        property string icon: ""
        property real depth: 4 * u
        property real radius: 14 * u
        property string tip: ""
        signal clicked()
        implicitWidth: label.length > 0 ? row.implicitWidth + 40 * u : 50 * u
        implicitHeight: 50 * u
        Accessible.role: Accessible.Button
        Accessible.name: tip.length > 0 ? tip : label
        activeFocusOnTab: true
        Keys.onReturnPressed: clicked()
        Keys.onSpacePressed: clicked()

        Rectangle {
            x: btn.depth; y: btn.depth
            width: btn.width; height: btn.height
            radius: btn.radius
            color: btn.ink
        }
        Rectangle {
            id: face
            readonly property real shift: ma.pressed ? btn.depth : (ma.containsMouse || btn.activeFocus ? -2 * btn.u : 0)
            x: shift; y: shift
            width: btn.width; height: btn.height
            radius: btn.radius
            color: btn.fill
            border.color: btn.ink
            border.width: 3 * btn.u
            Behavior on x { NumberAnimation { duration: 90 } }
            Behavior on y { NumberAnimation { duration: 90 } }
            Row {
                id: row
                anchors.centerIn: parent
                spacing: 10 * btn.u
                Text {
                    visible: btn.label.length > 0
                    text: btn.label
                    font.family: "Nunito"
                    font.weight: Font.ExtraBold
                    font.pixelSize: 18 * btn.u
                    color: btn.ink
                    anchors.verticalCenter: parent.verticalCenter
                }
                Image {
                    visible: btn.icon.length > 0
                    source: btn.icon.length > 0 ? "icons/" + btn.icon + ".svg" : ""
                    sourceSize.width: 24 * btn.u
                    sourceSize.height: 24 * btn.u
                    anchors.verticalCenter: parent.verticalCenter
                }
            }
        }
        MouseArea {
            id: ma
            anchors.fill: parent
            hoverEnabled: true
            cursorShape: Qt.PointingHandCursor
            onClicked: btn.clicked()
        }
    }

    // Champ de saisie « creusé » réutilisable
    component AyoField: FocusScope {
        id: field
        property real u: 1
        property color ink: "#22223A"
        property color paper: "#FBF7EE"
        property color accent: "#FF8A3D"
        property color errorColor: "#B4400E"
        property bool error: false
        property string accessibleName: ""
        property alias text: input.text
        property alias echoMode: input.echoMode
        signal accepted()
        signal escaped()
        implicitHeight: 54 * u

        Rectangle {
            anchors.fill: parent
            radius: 14 * field.u
            color: field.paper
            border.color: field.error ? field.errorColor : field.ink
            border.width: 3 * field.u
            clip: true
            // ombre intérieure : le champ est « creusé »
            Rectangle {
                x: 3 * field.u; y: 3 * field.u
                width: parent.width - 6 * field.u; height: 4 * field.u
                radius: 2 * field.u
                color: Qt.rgba(0.13, 0.13, 0.23, 0.14)
            }
            Rectangle {
                x: 3 * field.u; y: 3 * field.u
                width: 4 * field.u; height: parent.height - 6 * field.u
                radius: 2 * field.u
                color: Qt.rgba(0.13, 0.13, 0.23, 0.14)
            }
            TextInput {
                id: input
                anchors.fill: parent
                anchors.leftMargin: 18 * field.u
                anchors.rightMargin: 18 * field.u
                verticalAlignment: TextInput.AlignVCenter
                passwordCharacter: "●"
                font.family: "Nunito"
                font.pixelSize: 20 * field.u
                color: field.ink
                selectionColor: field.accent
                focus: true
                Accessible.name: field.accessibleName
                onAccepted: field.accepted()
                Keys.onEscapePressed: field.escaped()
            }
        }
    }

    // Fond
    Image {
        anchors.fill: parent
        source: config.background
        fillMode: Image.PreserveAspectCrop
        asynchronous: false
    }

    // Horloge
    Column {
        id: clockBlock
        anchors.horizontalCenter: parent.horizontalCenter
        y: 70 * root.u
        spacing: 2 * root.u
        Text {
            id: clock
            anchors.horizontalCenter: parent.horizontalCenter
            font.family: "Kalam"
            font.pixelSize: 124 * root.u
            color: root.ink
            text: Qt.formatTime(new Date(), "HH:mm")
        }
        Text {
            id: dateText
            anchors.horizontalCenter: parent.horizontalCenter
            font.family: "Nunito"
            font.weight: Font.ExtraBold
            font.pixelSize: 22 * root.u
            color: root.ink
            text: Qt.formatDate(new Date(), "dddd d MMMM")
        }
        Timer {
            interval: 1000; running: true; repeat: true
            onTriggered: {
                var d = new Date()
                clock.text = Qt.formatTime(d, "HH:mm")
                dateText.text = Qt.formatDate(d, "dddd d MMMM")
            }
        }
    }

    // Carte de connexion
    Item {
        id: card
        width: 440 * root.u
        height: cardCol.implicitHeight + 68 * root.u
        anchors.horizontalCenter: parent.horizontalCenter
        anchors.top: clockBlock.bottom
        anchors.topMargin: 36 * root.u

        Rectangle {
            x: 10 * root.u; y: 10 * root.u
            width: parent.width; height: parent.height
            radius: 28 * root.u
            color: root.ink
        }
        Rectangle {
            anchors.fill: parent
            radius: 28 * root.u
            color: "#FFFFFF"
            border.color: root.ink
            border.width: 3 * root.u
        }

        Column {
            id: cardCol
            anchors.top: parent.top
            anchors.topMargin: 34 * root.u
            anchors.horizontalCenter: parent.horizontalCenter
            width: parent.width - 76 * root.u
            spacing: 16 * root.u

            // Avatar + choix de l'utilisateur
            Item {
                width: parent.width
                height: 114 * root.u
                AyoButton {
                    u: root.u
                    visible: root.users.length > 1
                    icon: "left"; tip: "Utilisateur précédent"
                    width: 42 * root.u; height: 42 * root.u
                    radius: 21 * root.u; depth: 3 * root.u
                    anchors.verticalCenter: parent.verticalCenter
                    x: 0
                    onClicked: { root.userIndex = (root.userIndex + root.users.length - 1) % root.users.length; root.failed = false }
                }
                Item {
                    width: 108 * root.u; height: 108 * root.u
                    anchors.horizontalCenter: parent.horizontalCenter
                    Rectangle {
                        x: 5 * root.u; y: 5 * root.u
                        width: parent.width; height: parent.height
                        radius: width / 2; color: root.ink
                    }
                    Rectangle {
                        anchors.fill: parent
                        radius: width / 2
                        color: root.lilas
                        border.color: root.ink; border.width: 3 * root.u
                        Text {
                            anchors.centerIn: parent
                            text: root.initials
                            font.family: "Kalam"
                            font.pixelSize: 44 * root.u
                            color: root.ink
                        }
                    }
                }
                AyoButton {
                    u: root.u
                    visible: root.users.length > 1
                    icon: "right"; tip: "Utilisateur suivant"
                    width: 42 * root.u; height: 42 * root.u
                    radius: 21 * root.u; depth: 3 * root.u
                    anchors.verticalCenter: parent.verticalCenter
                    anchors.right: parent.right
                    anchors.rightMargin: 4 * root.u
                    onClicked: { root.userIndex = (root.userIndex + 1) % root.users.length; root.failed = false }
                }
            }

            Text {
                visible: !root.manualUser
                anchors.horizontalCenter: parent.horizontalCenter
                text: root.currentLabel
                font.family: "Kalam"
                font.pixelSize: 32 * root.u
                color: root.ink
            }

            Column {
                visible: root.manualUser
                width: parent.width
                spacing: 8 * root.u
                Text {
                    text: "Identifiant"
                    font.family: "Nunito"
                    font.weight: Font.ExtraBold
                    font.pixelSize: 15 * root.u
                    color: root.ink
                }
                AyoField {
                    id: userField
                    objectName: "userField"
                    u: root.u
                    ink: root.ink; paper: root.paper
                    accent: root.mandarine; errorColor: root.note
                    width: parent.width
                    error: root.failed
                    accessibleName: "Identifiant"
                    KeyNavigation.tab: password
                    onAccepted: password.forceActiveFocus()
                    onEscaped: text = ""
                    onTextChanged: root.failed = false
                }
            }

            Column {
                width: parent.width
                spacing: 8 * root.u
                Text {
                    text: "Mot de passe"
                    font.family: "Nunito"
                    font.weight: Font.ExtraBold
                    font.pixelSize: 15 * root.u
                    color: root.ink
                }
                AyoField {
                    id: password
                    u: root.u
                    ink: root.ink; paper: root.paper
                    accent: root.mandarine; errorColor: root.note
                    width: parent.width
                    error: root.failed
                    echoMode: TextInput.Password
                    accessibleName: "Mot de passe"
                    focus: true
                    KeyNavigation.backtab: root.manualUser ? userField : null
                    onAccepted: root.doLogin()
                    onEscaped: { text = ""; root.failed = false }
                    onTextChanged: if (text.length > 0) root.failed = false
                }
            }

            AyoButton {
                u: root.u
                width: parent.width
                height: 56 * root.u
                fill: root.mandarine
                depth: 5 * root.u
                label: root.busy ? "Connexion…" : "Entrer"
                icon: root.busy ? "" : "arrow"
                onClicked: root.doLogin()
            }

            Text {
                width: parent.width
                horizontalAlignment: Text.AlignHCenter
                visible: root.failed
                text: "Mot de passe incorrect, réessaie !"
                font.family: "Caveat"
                font.weight: Font.Bold
                font.pixelSize: 26 * root.u
                color: root.note
            }
        }
    }

    // Bas gauche : logo + session
    Row {
        anchors.left: parent.left
        anchors.bottom: parent.bottom
        anchors.margins: 40 * root.u
        spacing: 22 * root.u
        Row {
            spacing: 10 * root.u
            anchors.verticalCenter: parent.verticalCenter
            Image {
                source: "logo.svg"
                sourceSize.width: 40 * root.u
                sourceSize.height: 40 * root.u
                anchors.verticalCenter: parent.verticalCenter
            }
            Text {
                text: "ayo"
                font.family: "Kalam"
                font.pixelSize: 28 * root.u
                color: root.ink
                anchors.verticalCenter: parent.verticalCenter
            }
        }
        AyoButton {
            u: root.u
            visible: root.sessions.length > 1
            label: root.sessions.length > 0 ? root.sessions[root.sessionIndex] : ""
            icon: "session"
            tip: "Changer de session : " + label
            onClicked: root.sessionIndex = (root.sessionIndex + 1) % root.sessions.length
        }
    }

    // Bas droit : alimentation
    Row {
        anchors.right: parent.right
        anchors.bottom: parent.bottom
        anchors.margins: 40 * root.u
        spacing: 14 * root.u
        AyoButton {
            u: root.u
            visible: sddm.canSuspend
            icon: "suspend"; tip: "Mettre en veille"
            fill: root.lilas
            onClicked: sddm.suspend()
        }
        AyoButton {
            u: root.u
            visible: sddm.canReboot
            icon: "reboot"; tip: "Redémarrer"
            fill: root.beurre
            onClicked: sddm.reboot()
        }
        AyoButton {
            u: root.u
            visible: sddm.canPowerOff
            icon: "power"; tip: "Éteindre"
            fill: root.rose
            onClicked: sddm.powerOff()
        }
    }

    // Les listes sont remplies par les Repeater : on attend la fin du chargement
    Component.onCompleted: Qt.callLater(function () {
        if (root.manualUser) {
            if (userField.text.length === 0 && userModel.lastUser)
                userField.text = userModel.lastUser
            if (userField.text.length === 0) {
                userField.forceActiveFocus()
                return
            }
        }
        password.forceActiveFocus()
    })
}
