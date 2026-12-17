#include "mainwindow.h"

#include <QFormLayout>
#include <QHBoxLayout>
#include <QJsonDocument>
#include <QJsonObject>
#include <QLabel>
#include <QLineEdit>
#include <QMessageBox>

MainWindow::MainWindow(QWidget *parent)
    : QMainWindow(parent),
      deviceList(new QListWidget(this)),
      connectButton(new QPushButton("连接", this)),
      rightPane(new QWidget(this))
{
    setWindowTitle("远链 YuanLink — 主控端");

    deviceList->addItem("书房台式机");
    deviceList->addItem("公司笔记本");
    deviceList->setFixedWidth(240);

    codeEdit = new QLineEdit("ABCD EFGH JKLM", rightPane);
    auto *passwordEdit = new QLineEdit("7Kp2Qx", rightPane);
    passwordEdit->setEchoMode(QLineEdit::Password);
    auto *statusLabel = new QLabel("未连接", rightPane);
    auto *accountButton = new QPushButton("账号（可选）", rightPane);
    accountButton->setEnabled(false);

    auto *form = new QFormLayout(rightPane);
    form->addRow("设备码", codeEdit);
    form->addRow("临时密码", passwordEdit);
    form->addRow("状态", statusLabel);
    form->addRow(connectButton);
    form->addRow(accountButton);

    auto *layout = new QHBoxLayout;
    layout->addWidget(deviceList);
    layout->addWidget(rightPane);

    auto *central = new QWidget(this);
    central->setLayout(layout);
    setCentralWidget(central);

    connect(connectButton, &QPushButton::clicked, this, &MainWindow::connectToDevice);
    connect(&socket, &QTcpSocket::connected, this, &MainWindow::onConnected);
    connect(&socket, &QTcpSocket::readyRead, this, &MainWindow::onReadyRead);
}

void MainWindow::connectToDevice()
{
    socket.abort();
    socket.connectToHost("127.0.0.1", 21116);
}

void MainWindow::onConnected()
{
    const QJsonObject query{
        {"kind", "query_device"},
        {"device_code", "ABCD EFGH JKLM"},
    };
    socket.write(QJsonDocument(query).toJson(QJsonDocument::Compact) + "\n");
    socket.flush();
}

void MainWindow::onReadyRead()
{
    while (socket.canReadLine()) {
        const QString line = QString::fromUtf8(socket.readLine()).trimmed();
        const QJsonDocument document = QJsonDocument::fromJson(line.toUtf8());
        if (!document.isObject()) {
            continue;
        }
        const QJsonObject object = document.object();
        const QString kind = object.value("kind").toString();
        if (kind == "device_status" && object.value("status").toString() == "online") {
            const QJsonObject offer{
                {"kind", "offer"},
                {"device_code", codeEdit->text().trimmed()},
                {"sdp", "offer-from-controller"},
            };
            socket.write(QJsonDocument(offer).toJson(QJsonDocument::Compact) + "\n");
            socket.flush();
        } else if (kind == "answer") {
            QMessageBox::information(this, "远链", "会话已建立：" + object.value("sdp").toString());
        } else if (kind == "error") {
            QMessageBox::warning(this, "远链", "被控端不在线或未授权");
        }
    }
}
