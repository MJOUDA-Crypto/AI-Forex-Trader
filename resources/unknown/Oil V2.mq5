//+------------------------------------------------------------------+
//| Expert Advisor: 3-TP Oil Strategy EA with Regime Detector (MT5) |
//+------------------------------------------------------------------+
#include <Trade/Trade.mqh>
CTrade trade;

input double Lots         = 0.05;
input double SL_ATR_Mult  = 1.5;
input double TP1_ATR_Mult = 2.0;
input double TP2_ATR_Mult = 4.0;
input double TP3_ATR_Mult = 8.0;
input int    ATR_Period   = 14;
input const double EntryPriceInput = 0.0; // 0 = auto-detect breakout
input double MinVolume    = 100;
input int    FastMA       = 20;
input int    SlowMA       = 50;

bool PositionOpen = false;
ulong globalTicket;
double entryPrice, stopLoss, tp1, tp2, tp3;

//+------------------------------------------------------------------+
//| Expert Initialization                                            |
//+------------------------------------------------------------------+
input double TP_EUR1 = 20.0; // optional EUR TP1
input double TP_EUR2 = 40.0; // optional EUR TP2
input double TP_EUR3 = 80.0; // optional EUR TP3
input string LogFileName = "Oil_EUR_Trades.csv";
int OnInit()
{
   if (EntryPriceInput == 0.0)
   {
      int lookback = 3000;
      double highBuffer[], volBuffer[];
      double sum = 0.0;
      int count = 0;

      int volumeHandle = iCustom(_Symbol, _Period, "Volumes");
      if (CopyHigh(_Symbol, _Period, 0, lookback, highBuffer) > 0 &&
          CopyBuffer(volumeHandle, 0, 0, lookback, volBuffer) > 0)
      {
         for (int i = 20; i < lookback; i++)
         {
            double recentHigh = highBuffer[i];
            double avgVol = 0.0;
            for (int j = i - 20; j < i; j++) avgVol += volBuffer[j];
            avgVol /= 20.0;

            if (highBuffer[i] > highBuffer[i - 1] && volBuffer[i] > avgVol * 1.1)
            {
               sum += highBuffer[i];
               count++;
            }
         }
         entryPrice = sum / count;
         Print("[ENTRY AUTO] Computed EntryPrice from breakout analysis: ", entryPrice);
      }
   }
   return(INIT_SUCCEEDED);
}

//+------------------------------------------------------------------+
//| Regime Detector                                                  |
//+------------------------------------------------------------------+
bool IsBullRegime()
{
   int fastMA_handle = iMA(_Symbol, _Period, FastMA, 0, MODE_SMA, PRICE_CLOSE);
   int slowMA_handle = iMA(_Symbol, _Period, SlowMA, 0, MODE_SMA, PRICE_CLOSE);
   if (fastMA_handle == INVALID_HANDLE || slowMA_handle == INVALID_HANDLE) return false;

   double fastMA[], slowMA[];
   if (CopyBuffer(fastMA_handle, 0, 0, 1, fastMA) <= 0 || CopyBuffer(slowMA_handle, 0, 0, 1, slowMA) <= 0)
      return false;

   return (fastMA[0] > slowMA[0]);
}

//+------------------------------------------------------------------+
//| Fetch EURUSD price for synthetic conversion                      |
//+------------------------------------------------------------------+
double GetEURUSD()
{
   double rate = 1.0;
   if (!SymbolSelect("EURUSD", true)) return rate;
   rate = SymbolInfoDouble("EURUSD", SYMBOL_BID);
   return rate > 0 ? rate : 1.0;
}

//+------------------------------------------------------------------+
//| Expert Tick                                                      |
void OnTick()
{
   int atr_handle = iATR(_Symbol, _Period, ATR_Period);
   double atr_buffer[];
   if (CopyBuffer(atr_handle, 0, 0, 1, atr_buffer) <= 0) return;
   double price = SymbolInfoDouble(_Symbol, SYMBOL_ASK);

   long vol = (long)SymbolInfoInteger(_Symbol, SYMBOL_VOLUME);
   bool breakout = (EntryPriceInput == 0.0 && vol > MinVolume) || (EntryPriceInput > 0.0 && price > EntryPriceInput && vol > MinVolume);
   if (!PositionOpen && breakout && IsBullRegime()) {
      Print("[ENTRY] Breakout condition met. Entering trade at price: ", price);

      entryPrice = price;
      stopLoss = entryPrice - SL_ATR_Mult * atr_buffer[0];
      tp1 = entryPrice + TP1_ATR_Mult * atr_buffer[0];
      tp2 = entryPrice + TP2_ATR_Mult * atr_buffer[0];
      tp3 = entryPrice + TP3_ATR_Mult * atr_buffer[0];

      if (trade.Buy(Lots, _Symbol, price, stopLoss, tp1, "OilEntry")) {
         globalTicket = trade.ResultOrder();
         PositionOpen = true;
      }
   }

   if (PositionOpen) {
      Print("[MANAGE] Managing open position. Current Bid: ", SymbolInfoDouble(_Symbol, SYMBOL_BID));
      double currentPrice = SymbolInfoDouble(_Symbol, SYMBOL_BID);
      ulong posTicketTemp;
      double posLots;

      if (PositionSelect(_Symbol)) {
         double eurusd = GetEURUSD();
         double unrealizedUSD = (currentPrice - entryPrice) * posLots / SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_SIZE);
         double unrealizedEUR = unrealizedUSD / eurusd;
         Print("[P&L EUR] Unrealized PnL: ", unrealizedEUR, " EUR @ EURUSD=", eurusd);

         // EUR-based TP exits
         if (unrealizedEUR >= TP_EUR1 && posLots >= Lots * 0.9) {
            Print("[TP_EUR1] Unrealized EUR PnL exceeded ", TP_EUR1);
            trade.PositionClosePartial(_Symbol, posLots * 0.4);
         }
         if (unrealizedEUR >= TP_EUR2 && posLots >= Lots * 0.4) {
            Print("[TP_EUR2] Unrealized EUR PnL exceeded ", TP_EUR2);
            trade.PositionClosePartial(_Symbol, posLots * 0.3);
         }
         if (unrealizedEUR >= TP_EUR3 && posLots > 0.01) {
            Print("[TP_EUR3] Unrealized EUR PnL exceeded ", TP_EUR3);
            trade.PositionClose(_Symbol);
         }
         posLots = PositionGetDouble(POSITION_VOLUME);
         posTicketTemp = PositionGetInteger(POSITION_TICKET);

         if (currentPrice >= tp1 && posLots >= Lots * 0.9) {
            Print("[TP1] Hit TP1 at ", currentPrice);
            trade.PositionClosePartial(_Symbol, posLots * 0.4);
         }
         if (currentPrice >= tp2 && posLots >= Lots * 0.4) {
            Print("[TP2] Hit TP2 at ", currentPrice);
            trade.PositionClosePartial(_Symbol, posLots * 0.3);
         }
         if (currentPrice >= tp3 && posLots > 0.01) {
            Print("[TP3] Hit TP3 at ", currentPrice);
            trade.PositionClose(_Symbol);
         }
      }
   }
}
