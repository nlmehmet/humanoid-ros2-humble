// Drive only from the main Fortress window in the wheeled simulation.
#include <gz/gui/Application.hh>
#include <gz/gui/MainWindow.hh>
#include <gz/gui/Plugin.hh>
#include <gz/msgs/int32.pb.h>
#include <gz/plugin/Register.hh>
#include <gz/transport/Node.hh>

#include <QKeyEvent>
#include <QPointer>
#include <QQuickWindow>
#include <QSet>
#include <QTimer>

namespace
{
// Send motion intent only. Keep the bit order in sync with wheel_input.py.
int direction(int key)
{
  switch (key)
  {
    case Qt::Key_W: case Qt::Key_Up: return 1;
    case Qt::Key_S: case Qt::Key_Down: return 2;
    case Qt::Key_A: case Qt::Key_Q: case Qt::Key_Left: return 4;
    case Qt::Key_D: case Qt::Key_E: case Qt::Key_Right: return 8;
    case Qt::Key_Space: return 16;
    default: return 0;
  }
}
}

class WheelKeys final : public gz::gui::Plugin
{
  void LoadConfig(const tinyxml2::XMLElement *) override
  {
    this->title = "Wheel controls";
    auto *main = gz::gui::App()->findChild<gz::gui::MainWindow *>();
    if (!main) return;
    window = main->QuickWindow();
    pub = node.Advertise<gz::msgs::Int32>("/wheels/intent");
    window->installEventFilter(this);
    connect(&heartbeat, &QTimer::timeout, this, &WheelKeys::publish);
    heartbeat.start(50);
  }

  bool drivingWindow() const
  {
    if (!window || !window->isActive() || QGuiApplication::focusWindow() != window)
      return false;
    auto *item = window->activeFocusItem();
    return !item || !item->flags().testFlag(QQuickItem::ItemAcceptsInputMethod);
  }

  void publish()
  {
    const bool active = drivingWindow();
    if (!active) held.clear();
    int mask = 0;
    for (int key : held) mask |= direction(key);
    if (auto *hint = PluginItem())
    {
      hint->setProperty("focused", active);
      hint->setProperty("intent", mask);
    }
    gz::msgs::Int32 msg;
    msg.set_data(mask);
    pub.Publish(msg);
  }

  bool eventFilter(QObject *target, QEvent *event) override
  {
    if (target != window) return false;
    const auto type = event->type();
    if (type == QEvent::WindowDeactivate || type == QEvent::FocusOut ||
        type == QEvent::Hide || type == QEvent::Close)
    {
      held.clear();
      publish();
      return false;
    }
    if (type != QEvent::KeyPress && type != QEvent::KeyRelease &&
        type != QEvent::ShortcutOverride) return false;
    auto *e = static_cast<QKeyEvent *>(event);
    int key = e->key();
    if (!direction(key)) return false;
    if (type == QEvent::KeyRelease)
    {
      if (!e->isAutoRepeat() && held.remove(key)) publish();
      return false;
    }
    if (!drivingWindow() ||
        (e->modifiers() & (Qt::AltModifier | Qt::ControlModifier | Qt::MetaModifier)))
      return false;
    e->accept();
    if (type == QEvent::KeyPress && !e->isAutoRepeat())
    {
      if (key == Qt::Key_Space) held.clear();
      if (!held.contains(Qt::Key_Space)) held.insert(key);
      publish();
    }
    return true;
  }

  gz::transport::Node node;
  gz::transport::Node::Publisher pub;
  QPointer<QQuickWindow> window;
  QSet<int> held;
  QTimer heartbeat;
};

IGNITION_ADD_PLUGIN(WheelKeys, gz::gui::Plugin)
