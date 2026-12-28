// Serial bag runner for OpenVINS on ROS 2 (the idea of the authors' ROS 1 ros1_serial_msckf).
// Every IMU and stereo message reaches the estimator, in bag order, with no queues or threads
// in between. The estimator and its configuration are the released ones, unmodified.
// Parameters: config_path, path_bag, bag_start and bag_stop (s), count_path (optional log of tracked points), plus any OpenVINS parameter override.
#include <fstream>
#include <memory>
#include <rclcpp/rclcpp.hpp>
#include <rclcpp/serialization.hpp>
#include <rosbag2_cpp/reader.hpp>
#include <sensor_msgs/msg/image.hpp>
#include <sensor_msgs/msg/imu.hpp>

#include "core/VioManager.h"
#include "core/VioManagerOptions.h"
#include "ros/ROS2Visualizer.h"
#include "track/TrackBase.h"
#include "utils/print.h"

// Read-only access to the protected tracker, used only to log how many points are really tracked.
// (Explicit template instantiation may name protected members, so OpenVINS itself stays unmodified.)
template <class Tag, typename Tag::type M> struct Access { friend typename Tag::type get(Tag) { return M; } };
struct TrackTag { typedef std::shared_ptr<ov_core::TrackBase> ov_msckf::VioManager::*type; friend type get(TrackTag); };
template struct Access<TrackTag, &ov_msckf::VioManager::trackFEATS>;

using sensor_msgs::msg::Image;
using sensor_msgs::msg::Imu;

template <class T> std::shared_ptr<T> decode(const rosbag2_storage::SerializedBagMessage &m) {
  static rclcpp::Serialization<T> ser;
  rclcpp::SerializedMessage raw(*m.serialized_data);
  auto out = std::make_shared<T>();
  ser.deserialize_message(&raw, out.get());
  return out;
}

int main(int argc, char **argv) {
  rclcpp::init(argc, argv);
  rclcpp::NodeOptions opt;
  opt.allow_undeclared_parameters(true).automatically_declare_parameters_from_overrides(true);
  auto node = std::make_shared<rclcpp::Node>("run_serial", opt);
  std::string config, bag, verbosity = "INFO";
  double start = 0.0, stop = 1e9;
  node->get_parameter("config_path", config);
  node->get_parameter("path_bag", bag);
  node->get_parameter("bag_start", start);
  node->get_parameter("bag_stop", stop);

  auto parser = std::make_shared<ov_core::YamlParser>(config);
  parser->set_node(node);
  parser->parse_config("verbosity", verbosity);
  ov_core::Printer::setPrintLevel(verbosity);
  ov_msckf::VioManagerOptions params;
  params.print_and_load(parser);
  params.use_multi_threading_subs = false; // the update finishes before the next message is read
  params.use_multi_threading_pubs = false;
  auto sys = std::make_shared<ov_msckf::VioManager>(params);
  auto viz = std::make_shared<ov_msckf::ROS2Visualizer>(node, sys);
  if (!parser->successful()) return EXIT_FAILURE;

  std::string count_path;
  std::ofstream counts;
  if (node->get_parameter("count_path", count_path) && !count_path.empty()) counts.open(count_path);

  rosbag2_cpp::Reader reader;
  reader.open(bag);
  int64_t t_begin = -1;
  size_t n_imu = 0, n_stereo = 0, n_unpaired = 0;
  Image::SharedPtr c0, c1;
  while (rclcpp::ok() && reader.has_next()) {
    auto m = reader.read_next();
    if (t_begin < 0) t_begin = m->time_stamp;
    if ((m->time_stamp - t_begin) * 1e-9 < start) continue;
    if ((m->time_stamp - t_begin) * 1e-9 > stop) break;
    if (m->topic_name == "/imu0") { viz->callback_inertial(decode<Imu>(*m)); n_imu++; continue; }
    if (m->topic_name == "/cam0/image_raw") { if (c0) n_unpaired++; c0 = decode<Image>(*m); }
    if (m->topic_name == "/cam1/image_raw") { if (c1) n_unpaired++; c1 = decode<Image>(*m); }
    if (c0 && c1) {
      double dt = rclcpp::Time(c0->header.stamp).seconds() - rclcpp::Time(c1->header.stamp).seconds();
      if (std::abs(dt) < 0.002) {
        if (counts.is_open() && sys->initialized()) {
          auto obs = ((*sys).*get(TrackTag()))->get_last_obs();
          counts << obs[0].size() << " " << obs[1].size() << "\n";
        }
        viz->callback_stereo(c0, c1, 0, 1); n_stereo++; c0.reset(); c1.reset(); }
      else if (dt < 0) { c0.reset(); n_unpaired++; } else { c1.reset(); n_unpaired++; }
    }
  }
  printf("SERIAL imu=%zu stereo=%zu unpaired=%zu\n", n_imu, n_stereo, n_unpaired);
  rclcpp::shutdown();
  return 0;
}
