//
// Sumidero de paquetes procesados: mide retardo W y caudal efectivo (Práctica 4 RRNG)
//

package firewall;

simple SumideroMetricas
{
    parameters:
        @signal[endToEndDelay](type=simtime_t);
        @signal[normalPackets](type=long);

        @statistic[endToEndDelay](title="Retardo medio en el sistema (W)"; unit=s; record=mean,count,vector; interpolationmode=none);
        @statistic[normalPackets](title="Paquetes normales servidos"; record=count; interpolationmode=none);

        @display("i=block/sink");
    gates:
        input in;
}
