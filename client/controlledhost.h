#pragma once

#include <QObject>
#include <QTcpSocket>

class ControlledHost : public QObject
{
    Q_OBJECT

public:
    explicit ControlledHost(const QString &deviceCode = QString(), QObject *parent = nullptr);

    static QString serverAddress();
    void start();

private slots:
    void onConnected();
    void onReadyRead();

private:
    QTcpSocket socket;
    QString deviceCode;
};
