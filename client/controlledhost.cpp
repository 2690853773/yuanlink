#include "controlledhost.h"

#include <QHostAddress>
#include <QJsonDocument>
#include <QJsonObject>
#include <QNetworkInterface>
#include <QSettings>
#include <QStringList>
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

QString ControlledHost::serverAddress()
{
    QSettings settings("YuanLink", "YuanLink");
    const QString configured = settings.value("serverAddress").toString().trimmed();
    if (!configured.isEmpty()) {
        return configured;
    }
    const QString envAddress = qEnvironmentVariable("SIGNALING_SERVER").trimmed();
    if (!envAddress.isEmpty()) {
        return envAddress;
    }
    const QString portText = qEnvironmentVariable("SIGNALING_PORT").isEmpty()
        ? QStringLiteral("21116")
        : qEnvironmentVariable("SIGNALING_PORT");
    return QStringLiteral("127.0.0.1:") + portText;
}

void ControlledHost::start()
{
    const QStringList parts = serverAddress().split(':');
    socket.connectToHost(parts.at(0), parts.at(1).toUShort(nullptr));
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
