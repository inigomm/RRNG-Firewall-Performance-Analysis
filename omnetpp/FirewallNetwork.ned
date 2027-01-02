//
// Topología principal del simulador del cortafuegos (Práctica 4 RRNG)
//

package firewall;

network FirewallNetwork
{
    parameters:
        int numFlows = default(1);
        @display("bgb=620,260");
    submodules:
        generador[numFlows]: GeneradorTrafico {
            @display("p=90,80,c,100");
        }
        firewall: FirewallEngine {
            @display("p=310,130");
        }
        sumidero: SumideroMetricas {
            @display("p=530,130");
        }
    connections:
        for i = 0..numFlows-1 {
            generador[i].out --> firewall.in++;
        }
        firewall.out --> sumidero.in;
}
