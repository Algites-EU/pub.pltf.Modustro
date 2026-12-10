package eu.algites.pltf.modustro.builder.publication;

import eu.algites.pltf.modustro.builder.publication.model.AIcPublicationEndpoint;
import eu.algites.pltf.modustro.builder.publication.model.AIcPublicationPayload;
import eu.algites.pltf.modustro.builder.publication.model.AIcPublicationResult;

/** Allows a post-publication action to perform one nested publication through the scheduler-owned transport path. */
@FunctionalInterface
public interface AIiPublicationDelegate {
    AIcPublicationResult publish(AIcPublicationPayload aPayload, AIcPublicationEndpoint aEndpoint) throws Exception;
}
