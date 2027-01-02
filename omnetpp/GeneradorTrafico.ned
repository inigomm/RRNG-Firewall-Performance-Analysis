//
// Generador de tráfico Poisson parametrizable por flujo (Práctica 4 RRNG)
//

package firewall;

simple GeneradorTrafico
{
    parameters:
        int flowId = default(0);            // 0 = tráfico normal, 1 = tráfico DoS
        double lambdaKpps = default(10.0);  // Tasa media de llegadas en Kpps (si <= 0, no genera)
        int targetRule = default(1);        // Regla objetivo M >= 0
        @display("i=block/source");
    gates:
        output out;
}
