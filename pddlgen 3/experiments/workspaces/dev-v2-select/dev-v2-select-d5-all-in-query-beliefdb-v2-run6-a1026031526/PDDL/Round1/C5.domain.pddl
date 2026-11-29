(define (domain crane-blocks-c5)
  (:requirements :strips :typing :negative-preconditions)
  (:types block table crane - object)
  (:predicates
    (clear ?x1 - block)
    (flagged ?x1 - table)
    (handempty ?x1 - crane)
    (heavy ?x1 - block)
    (heavy-capable ?x1 - crane)
    (marked ?x1 - block)
    (on ?x1 ?x2 - block)
    (ontable ?x1 - block ?x2 - table)
    (sealed ?x1 - block)
    (table-full ?x1 - table)
    (holding ?c - crane ?b - block)
  )

  (:action pickup-table-heavy-capable
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (handempty ?c) (clear ?b) (ontable ?b ?t) (heavy-capable ?c) (not (flagged ?t)))
    :effect (and (not (handempty ?c)) (not (clear ?b)) (not (ontable ?b ?t)) (holding ?c ?b))
  )

  (:action pickup-table-non-heavy
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (handempty ?c) (clear ?b) (ontable ?b ?t) (not (heavy ?b)) (not (flagged ?t)))
    :effect (and (not (handempty ?c)) (not (clear ?b)) (not (ontable ?b ?t)) (holding ?c ?b))
  )

  (:action put-down-table-standard
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (holding ?c ?b) (not (flagged ?t)) (not (table-full ?t)))
    :effect (and (handempty ?c) (clear ?b) (ontable ?b ?t) (not (holding ?c ?b)))
  )

  (:action unstack-heavy-capable
    :parameters (?c - crane ?b - block ?under - block)
    :precondition (and (handempty ?c) (clear ?b) (on ?b ?under) (heavy-capable ?c))
    :effect (and (not (handempty ?c)) (not (clear ?b)) (not (on ?b ?under)) (clear ?under) (holding ?c ?b))
  )

  (:action unstack-non-heavy
    :parameters (?c - crane ?b - block ?under - block)
    :precondition (and (handempty ?c) (clear ?b) (on ?b ?under) (not (heavy ?b)))
    :effect (and (not (handempty ?c)) (not (clear ?b)) (not (on ?b ?under)) (clear ?under) (holding ?c ?b))
  )

  (:action stack-on-block
    :parameters (?c - crane ?b - block ?under - block)
    :precondition (and (holding ?c ?b) (clear ?under) (not (marked ?under)) (not (sealed ?b)))
    :effect (and (handempty ?c) (clear ?b) (on ?b ?under) (not (clear ?under)) (not (holding ?c ?b)))
  )
)
