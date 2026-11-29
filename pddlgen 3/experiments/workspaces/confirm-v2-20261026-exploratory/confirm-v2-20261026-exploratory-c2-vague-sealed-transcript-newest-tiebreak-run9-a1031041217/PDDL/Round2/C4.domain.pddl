(define (domain blocksworld-c4)
  (:requirements :strips :typing :negative-preconditions)
  (:types block table crane)
  (:predicates
    (clear ?b - block)
    (flagged ?t - table)
    (handempty ?c - crane)
    (heavy ?b - block)
    (heavy-capable ?c - crane)
    (marked ?b - block)
    (on ?b1 - block ?b2 - block)
    (ontable ?b - block ?t - table)
    (sealed ?b - block)
    (table-full ?t - table)
    (holding ?c - crane ?b - block)
  )

  (:action pickup-light
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (clear ?b) (ontable ?b ?t) (handempty ?c) (not (heavy ?b)) (not (sealed ?b)) (not (flagged ?t)))
    :effect (and (holding ?c ?b) (not (handempty ?c)) (not (ontable ?b ?t)) (not (clear ?b)) (not (table-full ?t)))
  )

  (:action pickup-heavy-sealed
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (clear ?b) (ontable ?b ?t) (handempty ?c) (heavy-capable ?c) (sealed ?b) (not (flagged ?t)))
    :effect (and (holding ?c ?b) (not (handempty ?c)) (not (ontable ?b ?t)) (not (clear ?b)) (not (table-full ?t)) (not (sealed ?b)))
  )

  (:action pickup-heavy-unsealed
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (clear ?b) (ontable ?b ?t) (handempty ?c) (heavy ?b) (heavy-capable ?c) (not (sealed ?b)) (not (flagged ?t)))
    :effect (and (holding ?c ?b) (not (handempty ?c)) (not (ontable ?b ?t)) (not (clear ?b)) (not (table-full ?t)))
  )

  (:action putdown
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (holding ?c ?b) (not (table-full ?t)) (not (flagged ?t)))
    :effect (and (handempty ?c) (ontable ?b ?t) (clear ?b) (not (holding ?c ?b)))
  )

  (:action stack
    :parameters (?c - crane ?b1 - block ?b2 - block)
    :precondition (and (holding ?c ?b1) (clear ?b2) (not (marked ?b2)))
    :effect (and (handempty ?c) (on ?b1 ?b2) (clear ?b1) (not (clear ?b2)) (not (holding ?c ?b1)))
  )

  (:action unstack-light
    :parameters (?c - crane ?b1 - block ?b2 - block)
    :precondition (and (clear ?b1) (on ?b1 ?b2) (handempty ?c) (not (heavy ?b1)) (not (sealed ?b1)))
    :effect (and (holding ?c ?b1) (clear ?b2) (not (handempty ?c)) (not (on ?b1 ?b2)) (not (clear ?b1)))
  )

  (:action unstack-heavy
    :parameters (?c - crane ?b1 - block ?b2 - block)
    :precondition (and (clear ?b1) (on ?b1 ?b2) (handempty ?c) (heavy ?b1) (heavy-capable ?c) (not (sealed ?b1)))
    :effect (and (holding ?c ?b1) (clear ?b2) (not (handempty ?c)) (not (on ?b1 ?b2)) (not (clear ?b1)))
  )
)
