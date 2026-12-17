#include "controlledhost.h"
#include "mainwindow.h"

#include <QApplication>
#include <QCoreApplication>
#include <QSettings>
#include <QStringList>
#include <QTimer>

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
    if (app.arguments().contains("--smoke")) {
        MainWindow window;
        window.show();
        QTimer::singleShot(500, &app, [] { QCoreApplication::exit(0); });
        return app.exec();
    }
    MainWindow window;
    window.show();
    return app.exec();
}
