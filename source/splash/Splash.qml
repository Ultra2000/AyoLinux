// Ayo — écran de démarrage de Plasma (KSplash, Qt 6)
// Le logo rebondit sur la feuille ; cinq tuiles en relief se remplissent
// au fil des étapes du démarrage (propriété « stage », réglée par ksplashqml).
import QtQuick

Rectangle {
    id: root
    width: 1920
    height: 1080
    color: paper

    property int stage: 0

    readonly property color ink: "#22223A"
    readonly property color paper: "#FBF7EE"
    readonly property var tileColors: ["#FF8A3D", "#FFD86B", "#2BB3A3", "#B9A6F5", "#FF9FB2"]

    // Échelle : tout est dessiné pour du 1920×1080
    readonly property real u: Math.max(0.6, Math.min(width / 1920, height / 1080))

    // Papier pointillé
    Item {
        anchors.fill: parent
        opacity: 0.13
        Repeater {
            model: Math.ceil(root.width / (48 * root.u)) * Math.ceil(root.height / (48 * root.u))
            delegate: Rectangle {
                readonly property int cols: Math.ceil(root.width / (48 * root.u))
                x: (index % cols) * 48 * root.u + 24 * root.u - width / 2
                y: Math.floor(index / cols) * 48 * root.u + 24 * root.u - height / 2
                width: 4.8 * root.u
                height: width
                radius: width / 2
                color: root.ink
            }
        }
    }

    Column {
        id: content
        anchors.centerIn: parent
        spacing: 26 * root.u
        opacity: 0
        Component.onCompleted: opacity = 1
        Behavior on opacity { NumberAnimation { duration: 400; easing.type: Easing.OutCubic } }

        // Logo qui rebondit, avec son ombre pleine qui s'écrase au sol
        Item {
            width: 200 * root.u
            height: 240 * root.u
            anchors.horizontalCenter: parent.horizontalCenter

            Rectangle {
                id: groundShadow
                width: 110 * root.u * (1 - logo.lift * 0.35)
                height: 14 * root.u
                radius: height / 2
                color: root.ink
                opacity: 0.18
                anchors.horizontalCenter: parent.horizontalCenter
                anchors.bottom: parent.bottom
            }

            Image {
                id: logo
                property real lift: 0
                source: "images/logo.png"
                width: 180 * root.u
                height: width
                sourceSize.width: 300
                sourceSize.height: 300
                smooth: true
                anchors.horizontalCenter: parent.horizontalCenter
                y: parent.height - height - 14 * root.u - lift * 36 * root.u

                SequentialAnimation on lift {
                    loops: Animation.Infinite
                    running: true
                    NumberAnimation { from: 0; to: 1; duration: 420; easing.type: Easing.OutQuad }
                    NumberAnimation { from: 1; to: 0; duration: 420; easing.type: Easing.InQuad }
                    PauseAnimation { duration: 160 }
                }
            }
        }

        Text {
            anchors.horizontalCenter: parent.horizontalCenter
            text: "ayo"
            font.family: "Kalam"
            font.weight: Font.Bold
            font.pixelSize: 84 * root.u
            color: root.ink
        }

        // Progression : une tuile se remplit à chaque étape
        Row {
            anchors.horizontalCenter: parent.horizontalCenter
            spacing: 22 * root.u
            Repeater {
                model: 5
                delegate: Item {
                    readonly property bool done: root.stage > index
                    width: 46 * root.u
                    height: 46 * root.u
                    Rectangle {  // ombre pleine
                        x: 5 * root.u; y: 5 * root.u
                        width: parent.width; height: parent.height
                        radius: 12 * root.u
                        color: root.ink
                        opacity: done ? 1 : 0.25
                        Behavior on opacity { NumberAnimation { duration: 250 } }
                    }
                    Rectangle {
                        width: parent.width; height: parent.height
                        radius: 12 * root.u
                        color: done ? root.tileColors[index] : "#FFFFFF"
                        border.color: root.ink
                        border.width: 3 * root.u
                        y: done ? 0 : 4 * root.u
                        x: y
                        Behavior on color { ColorAnimation { duration: 250 } }
                        Behavior on y { NumberAnimation { duration: 250; easing.type: Easing.OutBack } }
                    }
                }
            }
        }
    }
}
