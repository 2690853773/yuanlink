#pragma once

#include <QCloseEvent>
#include <QLabel>
#include <QListWidget>
#include <QMainWindow>
#include <QPushButton>
#include <QTcpSocket>
#include <QVBoxLayout>

class MainWindow : public QMainWindow
{
    Q_OBJECT

public:
    explicit MainWindow(QWidget *parent = nullptr);

private slots:
    void connectToDevice();
    void onReadyRead();
    void onConnected();

private:
    QTcpSocket socket;
    QListWidget *deviceList;
    QPushButton *connectButton;
    QWidget *rightPane;
    QLineEdit *codeEdit;
    QLabel *statusLabel;
};
