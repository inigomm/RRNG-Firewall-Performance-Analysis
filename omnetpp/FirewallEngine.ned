//
// Motor unificado de cortafuegos: cola FIFO (K-1) + CPU exclusiva ([DEC-02], [DEC-03])
//

package firewall;

simple FirewallEngine
{
    parameters:
        int K = default(512);                                // Capacidad total del sistema (K-1 en cola + 1 en CPU)
        double meanKernelTime @unit(s) = default(2.65us);    // 1/mu exacto
        double meanRuleTime @unit(s) = default(0.05us);      // 1/r exacto
        bool useErlangOptimization = default(true);          // true = gamma_d O(1); false = bucle de M eventos (T4)

        @signal[dropRate](type=long);
        @signal[cpuUtil](type=long);
        @signal[systemOccupancy](type=long);

        @statistic[dropRate](title="Probabilidad de perdida (P_loss)"; record=mean; interpolationmode=none);
        @statistic[cpuUtil](title="Utilizacion de CPU (U_util)"; record=timeavg,vector; interpolationmode=sample-hold);
        @statistic[systemOccupancy](title="Ocupacion del sistema (cola + CPU)"; unit=paquetes; record=timeavg,vector; interpolationmode=sample-hold);

        @display("i=abstract/router");
    gates:
        input in[];
        output out;
}
