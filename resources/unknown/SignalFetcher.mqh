class SignalFetcher {
public:
   static double GetSignal(string symbol) {
      string fileName = symbol + "_signal.txt";
      string content;
      int fileHandle = FileOpen(fileName, FILE_READ | FILE_TXT);
      if (fileHandle != INVALID_HANDLE) {
         content = FileReadString(fileHandle);
         FileClose(fileHandle);
         return StringToDouble(content);
      }
      return 0.0;
   }
};
