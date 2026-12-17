#include "controlledhost.h"
#include "mainwindow.h"

#include <QApplication>
#include <QSettings>
#include <QStringList>

int main(int argc, char *argv[])
{
    QApplication app(argc, argv);
    const QStringList arguments = app.arguments();
    if (arguments.contains("--controlled")) {
        QString code;
        for (const QString &argument : arguments) {
            if (argument.startsWith("--device-code=")) {
                code = argument.mid(QString("--device-code=").length());
            }
        }
        ControlledHost host(code);
        host.start();
        QSettings settings("YuanLink", "YuanLink");
        qInfo().noquote() << "设备码:" << settings.value("deviceCode").toString();
        return app.exec();
    }
    MainWindow window;
    window.show();
    return app.exec();
}
