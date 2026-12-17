#include "controlledhost.h"

#include <QJsonDocument>
#include <QJsonObject>
#include <QSettings>
#include <QUuid>

ControlledHost::ControlledHost(const QString &requestedCode, QObject *parent)
    : QObject(parent)
{
    QSettings settings("YuanLink", "YuanLink");
    deviceCode = requestedCode.isEmpty() ? settings.value("deviceCode").toString() : requestedCode;
    if (!requestedCode.isEmpty()) {
        settings.setValue("deviceCode", deviceCode);
    }
    if (deviceCode.isEmpty()) {
        const QString uuid = QUuid::createUuid().toString(QUuid::WithoutBraces).remove('-').toUpper();
        const QString compact = uuid.left(12);
        deviceCode = compact.left(4) + " " + compact.mid(4, 4) + " " + compact.mid(8, 4);
        settings.setValue("deviceCode", deviceCode);
    }

    connect(&socket, &QTcpSocket::connected, this, &ControlledHost::onConnected);
    connect(&socket, &QTcpSocket::readyRead, this, &ControlledHost::onReadyRead);
}

void ControlledHost::start()
{
    const QString portText = qEnvironmentVariable("SIGNALING_PORT").isEmpty()
        ? QStringLiteral("21116")
        : qEnvironmentVariable("SIGNALING_PORT");
    socket.connectToHost("127.0.0.1", portText.toUShort(nullptr));
}

void ControlledHost::onConnected()
{
    const QJsonObject message{
        {"kind", "register_device"},
        {"device_code", deviceCode},
    };
    socket.write(QJsonDocument(message).toJson(QJsonDocument::Compact) + "\n");
    socket.flush();
}

void ControlledHost::onReadyRead()
{
    while (socket.canReadLine()) {
        const QString line = QString::fromUtf8(socket.readLine()).trimmed();
        if (line.startsWith('{')) {
            continue;
        }
        socket.write(("answer:" + line + "\n").toUtf8());
        socket.flush();
    }
}
