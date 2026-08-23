import 'dart:convert';
import 'package:camera/camera.dart';
import 'package:flutter/material.dart';
import 'package:http/http.dart' as http;

late List<CameraDescription> cameras;

Future<void> main() async {
  WidgetsFlutterBinding.ensureInitialized();
  cameras = await availableCameras();
  runApp(const FabricLoopMobileApp());
}

class FabricLoopMobileApp extends StatelessWidget {
  const FabricLoopMobileApp({super.key});

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      debugShowCheckedModeBanner: false,
      title: 'FabricLoop Mobile',
      theme: ThemeData(
        brightness: Brightness.dark,
        scaffoldBackgroundColor: const Color(0xFF0F172A),
        colorScheme: ColorScheme.fromSeed(
          seedColor: Colors.cyan,
          brightness: Brightness.dark,
        ),
        useMaterial3: true,
      ),
      home: const CameraPage(),
    );
  }
}

class CameraPage extends StatefulWidget {
  const CameraPage({super.key});

  @override
  State<CameraPage> createState() => _CameraPageState();
}

class _CameraPageState extends State<CameraPage> {
  CameraController? _controller;
  bool _cameraReady = false;
  bool _sending = false;
  bool _testingConnection = false;
  bool _liveMode = false;

  final TextEditingController _ipController =
  TextEditingController(text: "192.168.57.223");
  final TextEditingController _portController =
  TextEditingController(text: "8000");

  String connectionStatus = "Not tested";
  String prettyResult = "No analysis yet.";

  String get backendBaseUrl =>
      "http://${_ipController.text.trim()}:${_portController.text.trim()}";

  String get inspectUrl => "$backendBaseUrl/inspect";
  String get liveUrl => "$backendBaseUrl/live_detect";
  String get healthUrl => "$backendBaseUrl/health";

  @override
  void initState() {
    super.initState();
    _initCamera();
  }

  Future<void> _initCamera() async {
    try {
      final CameraDescription backCamera = cameras.firstWhere(
            (camera) => camera.lensDirection == CameraLensDirection.back,
        orElse: () => cameras.first,
      );

      final controller = CameraController(
        backCamera,
        ResolutionPreset.low,
        enableAudio: false,
      );

      await controller.initialize();

      if (!mounted) return;

      setState(() {
        _controller = controller;
        _cameraReady = true;
      });
    } catch (e) {
      if (!mounted) return;
      setState(() {
        prettyResult = "Camera initialization error:\n$e";
      });
    }
  }

  Future<void> _testConnection() async {
    setState(() {
      _testingConnection = true;
      connectionStatus = "Testing...";
    });

    try {
      final response = await http
          .get(Uri.parse(healthUrl))
          .timeout(const Duration(seconds: 5));

      if (response.statusCode == 200) {
        setState(() {
          connectionStatus = "Connected to laptop backend";
        });
      } else {
        setState(() {
          connectionStatus = "Server responded with ${response.statusCode}";
        });
      }
    } catch (e) {
      setState(() {
        connectionStatus = "Connection failed: $e";
      });
    } finally {
      setState(() {
        _testingConnection = false;
      });
    }
  }

  Future<void> _captureAndSend() async {
    if (!_cameraReady || _controller == null || _sending) return;

    if (_liveMode) {
      _stopLiveDetection();
      await Future.delayed(const Duration(milliseconds: 400));
    }

    setState(() {
      _sending = true;
      prettyResult = "Capturing and sending...";
    });

    try {
      final XFile image = await _controller!.takePicture();

      final request = http.MultipartRequest(
        "POST",
        Uri.parse(inspectUrl),
      );

      request.fields["source"] = "mobile";
      request.files.add(
        await http.MultipartFile.fromPath("file", image.path),
      );

      final streamed = await request.send();
      final response = await http.Response.fromStream(streamed);

      if (response.statusCode == 200) {
        final Map<String, dynamic> data =
        jsonDecode(response.body) as Map<String, dynamic>;

        final List detections = (data["detections"] as List?) ?? [];
        final dynamic score = data["score"];
        final dynamic decision = data["decision"];
        final dynamic recommendation = data["recommendation"];

        String topClass = "No defect";
        String confidence = "--";
        String bbox = "--";

        if (detections.isNotEmpty) {
          final Map<String, dynamic> top =
          detections.first as Map<String, dynamic>;
          topClass = "${top["class"] ?? "Unknown"}";
          confidence = "${top["confidence"] ?? "--"}";
          bbox = "${top["bbox"] ?? "--"}";
        }

        setState(() {
          prettyResult =
          "CAPTURE RESULT\n\n"
              "Top class: $topClass\n"
              "Confidence: $confidence\n"
              "BBox: $bbox\n"
              "Score: $score\n"
              "Decision: $decision\n\n"
              "Recommendation:\n${_cleanRecommendation(recommendation)}";
        });
      } else {
        setState(() {
          prettyResult = "Server error ${response.statusCode}\n${response.body}";
        });
      }
    } catch (e) {
      setState(() {
        prettyResult = "Error: $e";
      });
    } finally {
      setState(() {
        _sending = false;
      });
    }
  }

  Future<void> _startLiveDetection() async {
    if (_controller == null || _liveMode) return;

    setState(() {
      _liveMode = true;
      prettyResult = "Live YOLO started...";
    });

    while (_liveMode) {
      try {
        final XFile image = await _controller!.takePicture();

        final request = http.MultipartRequest(
          "POST",
          Uri.parse(liveUrl),
        );

        request.files.add(
          await http.MultipartFile.fromPath("file", image.path),
        );

        final streamed = await request.send();
        final response = await http.Response.fromStream(streamed);

        if (response.statusCode == 200) {
          final data = jsonDecode(response.body) as Map<String, dynamic>;
          final detections = (data["detections"] as List?) ?? [];

          if (detections.isEmpty) {
            setState(() {
              prettyResult = "LIVE YOLO\n\nNo defect detected";
            });
          } else {
            final first = detections.first as Map<String, dynamic>;
            setState(() {
              prettyResult =
              "LIVE YOLO\n\n"
                  "Class: ${first["class"]}\n"
                  "Confidence: ${first["confidence"]}\n"
                  "BBox: ${first["bbox"]}\n\n"
                  "Laptop window should now show the video with red boxes.";
            });
          }
        }
      } catch (e) {
        setState(() {
          prettyResult = "Live error: $e";
        });
      }

      await Future.delayed(const Duration(milliseconds: 350));
    }
  }

  void _stopLiveDetection() {
    setState(() {
      _liveMode = false;
    });
  }

  String _cleanRecommendation(dynamic text) {
    if (text == null) return "";
    String value = text.toString().trim();
    value = value.replaceAll('“', '');
    value = value.replaceAll('”', '');
    value = value.replaceAll('«', '');
    value = value.replaceAll('»', '');
    value = value.replaceAll('"', '');
    return value;
  }

  @override
  void dispose() {
    _liveMode = false;
    _controller?.dispose();
    _ipController.dispose();
    _portController.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    if (!_cameraReady || _controller == null) {
      return const Scaffold(
        body: Center(child: CircularProgressIndicator()),
      );
    }

    return Scaffold(
      appBar: AppBar(
        title: const Text("FabricLoop Mobile"),
        centerTitle: true,
      ),
      body: Padding(
        padding: const EdgeInsets.all(14),
        child: Column(
          children: [
            Expanded(
              flex: 4,
              child: Container(
                decoration: BoxDecoration(
                  borderRadius: BorderRadius.circular(22),
                  border: Border.all(color: Colors.white12),
                ),
                clipBehavior: Clip.antiAlias,
                child: CameraPreview(_controller!),
              ),
            ),
            const SizedBox(height: 14),
            Container(
              padding: const EdgeInsets.all(14),
              decoration: BoxDecoration(
                color: const Color(0xFF111827),
                borderRadius: BorderRadius.circular(22),
                border: Border.all(color: Colors.white12),
              ),
              child: Column(
                children: [
                  Row(
                    children: [
                      Expanded(
                        flex: 3,
                        child: TextField(
                          controller: _ipController,
                          decoration: const InputDecoration(
                            labelText: "Laptop IP",
                            hintText: "192.168.x.x",
                            border: OutlineInputBorder(),
                          ),
                        ),
                      ),
                      const SizedBox(width: 10),
                      Expanded(
                        flex: 1,
                        child: TextField(
                          controller: _portController,
                          keyboardType: TextInputType.number,
                          decoration: const InputDecoration(
                            labelText: "Port",
                            border: OutlineInputBorder(),
                          ),
                        ),
                      ),
                    ],
                  ),
                  const SizedBox(height: 10),
                  SizedBox(
                    width: double.infinity,
                    child: ElevatedButton(
                      onPressed: _testingConnection ? null : _testConnection,
                      child: Text(
                        _testingConnection ? "Testing..." : "Test Connection",
                      ),
                    ),
                  ),
                  const SizedBox(height: 8),
                  Text(
                    connectionStatus,
                    style: const TextStyle(fontSize: 14),
                  ),
                ],
              ),
            ),
            const SizedBox(height: 14),
            Row(
              children: [
                Expanded(
                  child: ElevatedButton(
                    onPressed: _liveMode ? null : _startLiveDetection,
                    child: const Text("Start Live YOLO"),
                  ),
                ),
                const SizedBox(width: 10),
                Expanded(
                  child: ElevatedButton(
                    onPressed: _liveMode ? _stopLiveDetection : null,
                    child: const Text("Stop Live"),
                  ),
                ),
              ],
            ),
            const SizedBox(height: 10),
            SizedBox(
              width: double.infinity,
              child: ElevatedButton(
                onPressed: _sending ? null : _captureAndSend,
                style: ElevatedButton.styleFrom(
                  padding: const EdgeInsets.symmetric(vertical: 16),
                  backgroundColor: Colors.cyan,
                  foregroundColor: Colors.black,
                  shape: RoundedRectangleBorder(
                    borderRadius: BorderRadius.circular(18),
                  ),
                ),
                child: Text(_sending ? "Sending..." : "Capture & Analyze"),
              ),
            ),
            const SizedBox(height: 14),
            Expanded(
              flex: 3,
              child: Container(
                width: double.infinity,
                padding: const EdgeInsets.all(16),
                decoration: BoxDecoration(
                  color: const Color(0xFF111827),
                  borderRadius: BorderRadius.circular(22),
                  border: Border.all(color: Colors.white12),
                ),
                child: SingleChildScrollView(
                  child: Text(
                    prettyResult,
                    style: const TextStyle(fontSize: 15, height: 1.5),
                  ),
                ),
              ),
            ),
          ],
        ),
      ),
    );
  }
}