#include <lib/SignalFetcher.mqh>
#include <Trade\Trade.mqh>

input string TradeSymbol = "EURUSD";
input double BuyThreshold = 0.5;
input double SellThreshold = -0.5;
input double LotSize = 0.1;

CTrade trade;

int OnInit() {
   Print("EA Initialized for symbol: ", TradeSymbol);
   return INIT_SUCCEEDED;
}

void OnTick() {
   if (Symbol() != TradeSymbol) return;

   double signal = SignalFetcher::GetSignal(TradeSymbol);
   Print("Signal: ", DoubleToString(signal, 2));

   if (signal > BuyThreshold && PositionsTotal() == 0) {
      trade.Buy(LotSize, TradeSymbol);
      Print("Opened BUY order");
   }
   else if (signal < SellThreshold && PositionsTotal() == 0) {
      trade.Sell(LotSize, TradeSymbol);
      Print("Opened SELL order");
   }
}
