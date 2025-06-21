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
input double EntryPrice   = 75.00;
input double MinVolume    = 1000;
input int    FastMA       = 20;
input int    SlowMA       = 50;

bool PositionOpen = false;
ulong globalTicket;
double entryPrice, stopLoss, tp1, tp2, tp3;

//+------------------------------------------------------------------+
//| Expert Initialization                                            |
//+------------------------------------------------------------------+
int OnInit()
{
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
//| Expert Tick                                                      |
//+------------------------------------------------------------------+
void OnTick()
{
   int atr_handle = iATR(_Symbol, _Period, ATR_Period);
double atr_buffer[];
if (CopyBuffer(atr_handle, 0, 0, 1, atr_buffer) <= 0) return;
   double price = SymbolInfoDouble(_Symbol, SYMBOL_ASK);

   // Entry Condition with Regime Check
   long vol = (long)SymbolInfoInteger(_Symbol, SYMBOL_VOLUME);
   if (!PositionOpen && price > EntryPrice && vol > MinVolume && IsBullRegime())
   {
      entryPrice = price;
      stopLoss = entryPrice - SL_ATR_Mult * atr_buffer[0];
      tp1 = entryPrice + TP1_ATR_Mult * atr_buffer[0];
      tp2 = entryPrice + TP2_ATR_Mult * atr_buffer[0];
      tp3 = entryPrice + TP3_ATR_Mult * atr_buffer[0];

      if (trade.Buy(Lots, _Symbol, price, stopLoss, tp1, "OilEntry"))
      {
         globalTicket = trade.ResultOrder();
         PositionOpen = true;
      }
   }

   // Manage Take-Profits
   if (PositionOpen)
   {
      double currentPrice = SymbolInfoDouble(_Symbol, SYMBOL_BID);
      ulong posTicketTemp;
      double posLots;

      if (PositionSelect(_Symbol))
      {
         posLots = PositionGetDouble(POSITION_VOLUME);
         posTicketTemp = PositionGetInteger(POSITION_TICKET);

         // TP1 hit
         if (currentPrice >= tp1 && posLots >= Lots * 0.9)
            trade.PositionClosePartial(_Symbol, posLots * 0.4);

         // TP2 hit
         if (currentPrice >= tp2 && posLots >= Lots * 0.4)
            trade.PositionClosePartial(_Symbol, posLots * 0.3);

         // TP3 hit or trailing
         if (currentPrice >= tp3 && posLots > 0.01)
            trade.PositionClose(_Symbol);
      }
   }
}
