<?php
/**
 * Template : lecteur de leçon (vidéo, texte ou quiz).
 *
 * Variable disponible : $lecon_id.
 */
if ( ! defined( 'ABSPATH' ) ) {
	exit;
}

$formation_id = absint( get_post_meta( $lecon_id, '_sntpt_formation_id', true ) );
$type         = get_post_meta( $lecon_id, '_sntpt_type', true );
$video_url    = get_post_meta( $lecon_id, '_sntpt_video_url', true );
$gratuit      = get_post_meta( $lecon_id, '_sntpt_gratuit', true );
$user_id      = get_current_user_id();

$inscrit    = $user_id ? SNTPT_Helpers::est_inscrit( $user_id, $formation_id ) : null;
$accessible = $gratuit || $inscrit || ( $user_id && current_user_can( 'gerer_formations' ) );

$lecons   = SNTPT_Helpers::get_lecons_formation( $formation_id );
$position = 0;
foreach ( $lecons as $i => $l ) {
	if ( (int) $l->ID === (int) $lecon_id ) {
		$position = $i;
		break;
	}
}
$precedente = isset( $lecons[ $position - 1 ] ) ? $lecons[ $position - 1 ] : null;
$suivante   = isset( $lecons[ $position + 1 ] ) ? $lecons[ $position + 1 ] : null;
?>
<div class="sntpt-lecon" data-lecon-id="<?php echo esc_attr( $lecon_id ); ?>" data-formation-id="<?php echo esc_attr( $formation_id ); ?>">

	<p class="sntpt-lecon__fil"><a href="<?php echo esc_url( get_permalink( $formation_id ) ); ?>">« <?php echo esc_html( get_the_title( $formation_id ) ); ?></a></p>

	<?php if ( ! $accessible ) : ?>
		<div class="sntpt-alerte sntpt-lecon__verrouillee">
			<?php if ( ! is_user_logged_in() ) : ?>
				<p><?php esc_html_e( 'Connectez-vous et inscrivez-vous à la formation pour accéder à cette leçon.', 'sntpt-formation' ); ?></p>
			<?php else : ?>
				<p><?php esc_html_e( 'Inscrivez-vous à la formation pour accéder à cette leçon.', 'sntpt-formation' ); ?></p>
			<?php endif; ?>
			<a class="sntpt-btn sntpt-btn--principal" href="<?php echo esc_url( get_permalink( $formation_id ) ); ?>"><?php esc_html_e( "Retour à la formation", 'sntpt-formation' ); ?></a>
		</div>
	<?php else : ?>

		<?php if ( 'video' === $type && $video_url ) : ?>
			<div class="sntpt-lecon__video">
				<?php if ( SNTPT_Helpers::est_video_fichier( $video_url ) ) : ?>
					<video controls src="<?php echo esc_url( $video_url ); ?>" style="width:100%;"></video>
				<?php else : ?>
					<iframe src="<?php echo esc_url( SNTPT_Helpers::get_embed_url( $video_url ) ); ?>" frameborder="0" allowfullscreen allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture"></iframe>
				<?php endif; ?>
			</div>
		<?php endif; ?>

		<div class="sntpt-lecon__contenu">
			<?php echo wpautop( do_shortcode( get_post_field( 'post_content', $lecon_id ) ) ); ?>
		</div>

		<?php if ( 'quiz' === $type ) :
			$quiz = SNTPT_Helpers::get_quiz_by_lecon( $lecon_id );
			if ( $quiz ) :
				$questions = SNTPT_Quiz::get_questions_publiques( $quiz->ID );
				?>
				<div class="sntpt-quiz" data-quiz-id="<?php echo esc_attr( $quiz->ID ); ?>">
					<h3><?php esc_html_e( 'Quiz de validation', 'sntpt-formation' ); ?></h3>
					<?php if ( empty( $questions ) ) : ?>
						<p><?php esc_html_e( 'Ce quiz est en cours de préparation.', 'sntpt-formation' ); ?></p>
					<?php else : ?>
						<form class="sntpt-quiz__formulaire">
							<?php foreach ( $questions as $q ) : ?>
								<fieldset class="sntpt-quiz__question">
									<legend><?php echo esc_html( $q['question'] ); ?></legend>
									<?php foreach ( $q['options'] as $opt_index => $option ) : ?>
										<label class="sntpt-quiz__option">
											<input type="radio" name="q_<?php echo esc_attr( $q['index'] ); ?>" value="<?php echo esc_attr( $opt_index ); ?>" required>
											<?php echo esc_html( $option ); ?>
										</label>
									<?php endforeach; ?>
								</fieldset>
							<?php endforeach; ?>
							<button type="submit" class="sntpt-btn sntpt-btn--principal"><?php esc_html_e( 'Valider mes réponses', 'sntpt-formation' ); ?></button>
						</form>
						<div class="sntpt-quiz__resultat" aria-live="polite"></div>
					<?php endif; ?>
				</div>
			<?php else : ?>
				<p><?php esc_html_e( 'Aucun quiz n\'est encore configuré pour cette leçon.', 'sntpt-formation' ); ?></p>
			<?php endif; ?>
		<?php else : ?>
			<button class="sntpt-btn sntpt-btn--principal sntpt-btn-marquer-termine" data-lecon-id="<?php echo esc_attr( $lecon_id ); ?>">
				✓ <?php esc_html_e( 'Marquer comme terminé', 'sntpt-formation' ); ?>
			</button>
			<p class="sntpt-lecon-message" aria-live="polite"></p>
		<?php endif; ?>

		<nav class="sntpt-lecon__navigation">
			<?php if ( $precedente ) : ?>
				<a href="<?php echo esc_url( get_permalink( $precedente->ID ) ); ?>">← <?php echo esc_html( get_the_title( $precedente ) ); ?></a>
			<?php else : ?>
				<span></span>
			<?php endif; ?>
			<?php if ( $suivante ) : ?>
				<a href="<?php echo esc_url( get_permalink( $suivante->ID ) ); ?>"><?php echo esc_html( get_the_title( $suivante ) ); ?> →</a>
			<?php endif; ?>
		</nav>

	<?php endif; ?>
</div>
