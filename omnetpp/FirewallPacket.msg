//
// Definición del paquete de red para la simulación del cortafuegos (Práctica 4 RRNG)
//

packet FirewallPacket
{
    int flowId = 0;      // 0 = flujo normal (legítimo), 1 = flujo de ataque DoS
    int targetRule = 1;  // Posición M de la regla objetivo (M >= 0; M = 0 en Test T1 M/M/1/K)
}
